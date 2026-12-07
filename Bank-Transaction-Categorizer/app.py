"""
AI-19: Bank Transaction Categorizer
Run locally with: streamlit run app.py

Security:
- Uses synthetic transaction data only.
- Reads GROQ_API_KEY from Streamlit secrets or environment variables.
- Never hardcodes API credentials.
- Masks account/reference-like identifiers before sending narrations to Groq.
"""

import json
import os
import re
from typing import Any, Dict, List

import pandas as pd
import streamlit as st
from groq import Groq


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="AI-19 Bank Transaction Categorizer",
    page_icon="💳",
    layout="wide",
)

MODEL_NAME = "openai/gpt-oss-20b"
REQUIRED_COLUMNS = ["txn_date", "narration", "debit", "credit", "balance"]
CATEGORIES = ["Food", "Rent", "Shopping", "Salary", "Transfer", "EMI", "Other"]
DEFAULT_BATCH_SIZE = 20


# ---------------------------------------------------------------------
# Styling and helpers
# ---------------------------------------------------------------------
st.title("💳 Bank Transaction Categorizer")
st.caption(
    "AI-assisted transaction categorization with Pandas-based monthly reporting. "
    "Use synthetic statements only; do not upload real or confidential bank data."
)


def get_api_key() -> str:
    """Read the Groq key from Streamlit secrets first, then environment."""
    try:
        secret_value = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        secret_value = ""
    return str(secret_value or os.getenv("GROQ_API_KEY", "")).strip()


def get_groq_client() -> Groq:
    key = get_api_key()
    if not key:
        raise RuntimeError(
            "Groq API key not found. Add GROQ_API_KEY to .streamlit/secrets.toml "
            "or set it as an environment variable."
        )
    return Groq(api_key=key)


def is_blank(value: Any) -> bool:
    if pd.isna(value):
        return True
    return str(value).strip() == ""


def mask_identifiers(text: Any) -> str:
    """
    Mask likely account numbers and reference-like identifiers.
    The original narration remains local and is never sent to Groq.
    """
    value = str(text)

    # Mask long digit sequences, optionally separated by spaces or hyphens.
    value = re.sub(
        r"(?<!\d)(?:\d[\s-]?){6,}(?!\d)",
        "[REDACTED_NUMBER]",
        value,
    )

    # Mask common reference/account labels followed by an identifier.
    value = re.sub(
        r"(?i)\b(account|a/c|acct|ref|reference|utr|rrn|txn|transaction)"
        r"[\s:#/-]*[A-Z0-9-]{4,}\b",
        r"\1 [REDACTED_ID]",
        value,
    )
    return value[:250]


def validate_and_prepare_csv(uploaded_file) -> pd.DataFrame:
    """Read and validate the uploaded bank-statement-style CSV."""
    try:
        df = pd.read_csv(uploaded_file)
    except pd.errors.EmptyDataError:
        raise ValueError("The uploaded CSV is empty.")
    except Exception as exc:
        raise ValueError(f"Could not read the CSV file: {exc}")

    if df.empty:
        raise ValueError("The uploaded CSV contains headers but no transaction rows.")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError("Missing required column(s): " + ", ".join(missing))

    # Work only with required fields; preserve the original narration for display.
    df = df[REQUIRED_COLUMNS].copy()
    df["narration"] = df["narration"].fillna("").astype(str).str.strip()

    if (df["narration"] == "").any():
        bad_rows = (df.index[df["narration"] == ""].to_series() + 2).tolist()
        raise ValueError(
            "Narration is blank in CSV row(s): "
            + ", ".join(map(str, bad_rows[:10]))
            + ". Each transaction needs a description."
        )

    parsed_dates = pd.to_datetime(df["txn_date"], errors="coerce")
    invalid_dates = parsed_dates.isna()
    if invalid_dates.any():
        bad_rows = (df.index[invalid_dates].to_series() + 2).tolist()
        raise ValueError(
            "Invalid or missing txn_date in CSV row(s): "
            + ", ".join(map(str, bad_rows[:10]))
        )
    df["txn_date"] = parsed_dates

    # Empty debit/credit cells become NaN; non-empty values must be numeric.
    for col in ["debit", "credit", "balance"]:
        raw = df[col]
        nonblank = raw.notna() & raw.astype(str).str.strip().ne("")
        converted = pd.to_numeric(raw.where(nonblank), errors="coerce")
        invalid = nonblank & converted.isna()
        if invalid.any():
            bad_rows = (df.index[invalid].to_series() + 2).tolist()
            raise ValueError(
                f"Non-numeric value in {col} at CSV row(s): "
                + ", ".join(map(str, bad_rows[:10]))
            )
        df[col] = converted

    # Negative transaction amounts are not accepted; credits/debits are positive values.
    for col in ["debit", "credit"]:
        negative = df[col].notna() & (df[col] < 0)
        if negative.any():
            bad_rows = (df.index[negative].to_series() + 2).tolist()
            raise ValueError(
                f"Negative {col} amount in CSV row(s): "
                + ", ".join(map(str, bad_rows[:10]))
            )

    has_debit = df["debit"].notna()
    has_credit = df["credit"].notna()
    invalid_side = has_debit == has_credit  # both filled OR both empty
    if invalid_side.any():
        bad_rows = (df.index[invalid_side].to_series() + 2).tolist()
        raise ValueError(
            "Each transaction must have exactly one of debit or credit filled. "
            "Problematic CSV row(s): " + ", ".join(map(str, bad_rows[:15]))
        )

    if df["balance"].isna().any():
        bad_rows = (df.index[df["balance"].isna()].to_series() + 2).tolist()
        raise ValueError(
            "Missing balance in CSV row(s): "
            + ", ".join(map(str, bad_rows[:10]))
        )

    # Stable, zero-based row indexes are used only for this categorization run.
    df = df.reset_index(drop=True)
    df["txn_index"] = df.index.astype(int)
    return df


def extract_json_object(text: str) -> Any:
    """Parse a JSON response, tolerating a surrounding Markdown code fence."""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try extracting the outermost JSON object if the model added prose.
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


def categorize_batch(client: Groq, batch: pd.DataFrame) -> List[Dict[str, Any]]:
    """Ask Groq to categorize one batch and return validated raw records."""
    items = [
        {
            "txn_index": int(row.txn_index),
            "narration": mask_identifiers(row.narration),
        }
        for row in batch.itertuples(index=False)
    ]

    prompt = f"""
You are a careful bank transaction categorization assistant.
Categorize every supplied transaction into exactly one category from:
{", ".join(CATEGORIES)}.

Rules:
- Use only the supplied narration and its transaction index.
- Do not invent, omit, duplicate, or change transaction indexes.
- If the narration is ambiguous or insufficient, choose "Other" and use
  a suitably low confidence score.
- Confidence must be a numeric value from 0.0 to 1.0.
- Return ONLY one valid JSON object in this exact shape:
  {{"transactions":[
    {{"txn_index":0,"category":"Food","confidence":0.95}}
  ]}}
- Do not include Markdown fences or explanations.

Transactions:
{json.dumps(items, ensure_ascii=False)}
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "Return strictly valid JSON matching the requested schema.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    if not response.choices:
        raise ValueError("Groq returned an empty response.")
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Groq returned an empty message.")

    parsed = extract_json_object(content)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("transactions"), list):
        raise ValueError("AI JSON must contain a 'transactions' list.")
    return parsed["transactions"]


def categorize_all(client: Groq, df: pd.DataFrame, batch_size: int) -> pd.DataFrame:
    """Categorize all rows in batches and reject malformed/incomplete AI output."""
    results: Dict[int, Dict[str, Any]] = {}
    progress = st.progress(0, text="Preparing transaction batches...")
    status = st.empty()
    batches = [
        df.iloc[start : start + batch_size]
        for start in range(0, len(df), batch_size)
    ]

    try:
        for batch_number, batch in enumerate(batches, start=1):
            status.info(f"Categorizing batch {batch_number} of {len(batches)}...")
            records = categorize_batch(client, batch)

            expected_indexes = set(batch["txn_index"].astype(int).tolist())
            seen_in_batch = set()

            for record in records:
                if not isinstance(record, dict):
                    raise ValueError("AI returned a transaction entry that is not a JSON object.")

                required = {"txn_index", "category", "confidence"}
                if not required.issubset(record.keys()):
                    raise ValueError(
                        "AI response is missing one or more required fields: "
                        "txn_index, category, confidence."
                    )

                idx = record["txn_index"]
                if isinstance(idx, bool) or not isinstance(idx, int):
                    raise ValueError("AI returned a non-integer txn_index.")
                if idx not in expected_indexes:
                    raise ValueError(f"AI returned an unexpected txn_index: {idx}.")
                if idx in seen_in_batch or idx in results:
                    raise ValueError(f"AI returned duplicate txn_index: {idx}.")
                seen_in_batch.add(idx)

                category = record["category"]
                if not isinstance(category, str) or category not in CATEGORIES:
                    raise ValueError(f"AI returned an invalid category for transaction {idx}.")

                confidence = record["confidence"]
                if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
                    raise ValueError(f"AI returned invalid confidence for transaction {idx}.")
                confidence = float(confidence)
                if not 0.0 <= confidence <= 1.0:
                    raise ValueError(f"AI confidence for transaction {idx} is outside 0 to 1.")

                results[idx] = {
                    "category": category,
                    "confidence": confidence,
                }

            missing_from_batch = expected_indexes - seen_in_batch
            if missing_from_batch:
                raise ValueError(
                    "AI omitted transaction index(es): "
                    + ", ".join(map(str, sorted(missing_from_batch)))
                )

            progress.progress(
                batch_number / len(batches),
                text=f"Completed {batch_number} of {len(batches)} batches",
            )

    finally:
        status.empty()

    progress.empty()

    if len(results) != len(df):
        missing = sorted(set(df["txn_index"].astype(int)) - set(results))
        raise ValueError(
            "Categorization incomplete. Missing transaction index(es): "
            + ", ".join(map(str, missing[:20]))
        )

    out = df.copy()
    out["category"] = out["txn_index"].map(lambda idx: results[int(idx)]["category"])
    out["confidence"] = out["txn_index"].map(lambda idx: results[int(idx)]["confidence"])
    return out


def add_review_status(df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    out = df.copy()
    out["review_status"] = out["confidence"].apply(
        lambda score: "Accepted" if score >= threshold else "Needs review"
    )
    out["included_in_totals"] = out["review_status"].eq("Accepted")
    return out


def calculate_monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """All financial totals are calculated locally using Pandas."""
    accepted = df[df["included_in_totals"]].copy()
    accepted["month"] = accepted["txn_date"].dt.to_period("M").astype(str)
    accepted["income"] = accepted["credit"].fillna(0.0)
    accepted["spending"] = accepted["debit"].fillna(0.0)

    summary = (
        accepted.groupby("month", as_index=False)
        .agg(
            income=("income", "sum"),
            spending=("spending", "sum"),
            accepted_transactions=("txn_index", "count"),
        )
    )
    summary["savings"] = summary["income"] - summary["spending"]
    return summary.sort_values("month")


def generate_monthly_insight(client: Groq, summary: pd.DataFrame, category_totals: pd.DataFrame) -> str:
    """Generate narrative commentary from already-calculated aggregates only."""
    if summary.empty:
        return "There are no confidence-accepted transactions to summarize."

    compact_summary = summary.round(2).to_dict(orient="records")
    compact_categories = category_totals.round(2).to_dict(orient="records")

    prompt = f"""
Write a short, plain-language monthly spending insight (3-5 sentences)
based ONLY on these pre-calculated figures. Do not recalculate, invent,
or alter any amounts. Mention notable spending categories and monthly
income/spending/savings patterns where useful. State that figures are
based only on accepted transactions. Do not give financial advice.

Monthly figures:
{json.dumps(compact_summary)}

Accepted debit spending by month and category:
{json.dumps(compact_categories)}
"""
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You write concise, factual spending summaries."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    if not response.choices or not response.choices[0].message.content:
        raise ValueError("Groq returned an empty insight.")
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    confidence_threshold = st.slider(
        "Confidence threshold",
        min_value=0.0,
        max_value=1.0,
        value=0.70,
        step=0.05,
        help="Transactions below this score are marked Needs review and excluded from automatic totals.",
    )
    batch_size = st.selectbox(
        "Transactions per AI batch",
        options=[10, 20, 25, 50],
        index=1,
    )
    st.caption(f"Groq model: `{MODEL_NAME}`")
    st.caption("Only synthetic statements should be uploaded.")


# ---------------------------------------------------------------------
# Upload and validate
# ---------------------------------------------------------------------
st.subheader("1. Upload bank transactions")
uploaded_file = st.file_uploader(
    "Choose a synthetic bank transaction CSV",
    type=["csv"],
    help="Required columns: txn_date, narration, debit, credit, balance.",
)

if uploaded_file is None:
    st.info(
        "Upload your synthetic `bank_transactions.csv` file to begin. "
        "The app requires at least one transaction and all five required columns."
    )
    st.markdown("**Required CSV columns:**")
    st.code("txn_date,narration,debit,credit,balance", language="text")
    st.stop()

try:
    raw_df = validate_and_prepare_csv(uploaded_file)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

st.success(f"CSV validated successfully: {len(raw_df)} transaction(s) loaded.")
st.dataframe(
    raw_df[REQUIRED_COLUMNS],
    use_container_width=True,
    hide_index=True,
)
st.caption(
    "Transaction descriptions are retained locally for display. Only masked narrations "
    "and temporary row indexes are sent to Groq."
)


# ---------------------------------------------------------------------
# AI categorization
# ---------------------------------------------------------------------
st.subheader("2. Categorize transactions with Groq AI")
st.write(
    "The app sends masked narration text in batches. Groq returns JSON labels and "
    "confidence scores; Python validates every response before using it."
)

if not get_api_key():
    st.error(
        "GROQ_API_KEY is missing. Add it to `.streamlit/secrets.toml` as "
        '`GROQ_API_KEY = "your_key"` or set the GROQ_API_KEY environment variable. '
        "Then restart the app."
    )
    st.stop()

if st.button("Categorize transactions", type="primary", use_container_width=True):
    try:
        groq_client = get_groq_client()
        with st.spinner("Calling Groq and validating the batch responses..."):
            categorized = categorize_all(groq_client, raw_df, int(batch_size))
        st.session_state["categorized_transactions"] = categorized
        st.session_state["categorized_source_name"] = uploaded_file.name
        st.success("All transactions were categorized and the JSON responses were validated.")
    except Exception as exc:
        st.session_state.pop("categorized_transactions", None)
        st.error(
            "Categorization failed. No transactions have been included in totals. "
            f"Details: {exc}"
        )
        st.info(
            "Check your API key, model availability, internet connection, Groq limits, "
            "and the error details above. You can try again after correcting the issue."
        )

# Reuse results only for the same uploaded filename; threshold can change without another API call.
categorized_df = st.session_state.get("categorized_transactions")
source_name = st.session_state.get("categorized_source_name")
if categorized_df is None or source_name != uploaded_file.name:
    st.stop()

result_df = add_review_status(categorized_df, confidence_threshold)


# ---------------------------------------------------------------------
# Results and review
# ---------------------------------------------------------------------
st.subheader("3. Categorized transactions")

accepted_count = int(result_df["included_in_totals"].sum())
review_count = int((~result_df["included_in_totals"]).sum())

m1, m2, m3 = st.columns(3)
m1.metric("Total transactions", f"{len(result_df):,}")
m2.metric("Accepted", f"{accepted_count:,}")
m3.metric("Needs review", f"{review_count:,}")

display_columns = [
    "txn_date",
    "narration",
    "debit",
    "credit",
    "balance",
    "category",
    "confidence",
    "review_status",
]
st.dataframe(
    result_df[display_columns].style.apply(
        lambda row: [
            "background-color: #fff3cd; color: #664d03"
            if row["review_status"] == "Needs review"
            else ""
            for _ in row
        ],
        axis=1,
    ),
    use_container_width=True,
    hide_index=True,
)

review_df = result_df[result_df["review_status"] == "Needs review"]
with st.expander(f"View transactions needing manual review ({review_count})", expanded=review_count > 0):
    if review_df.empty:
        st.success("No transactions are below the selected confidence threshold.")
    else:
        st.warning(
            "These rows are excluded from all automatic income, spending, savings, "
            "and category totals."
        )
        st.dataframe(
            review_df[display_columns],
            use_container_width=True,
            hide_index=True,
        )


# ---------------------------------------------------------------------
# Monthly calculations and charts (Pandas only)
# ---------------------------------------------------------------------
st.subheader("4. Monthly financial summary")
summary_df = calculate_monthly_summary(result_df)

if summary_df.empty:
    st.warning(
        "No transactions meet the confidence threshold. Increase or adjust the threshold "
        "only if appropriate; no automatic totals are shown for unaccepted rows."
    )
else:
    latest_month = summary_df.iloc[-1]
    c1, c2, c3 = st.columns(3)
    c1.metric("Latest month income", f"₹{latest_month['income']:,.2f}")
    c2.metric("Latest month spending", f"₹{latest_month['spending']:,.2f}")
    c3.metric("Latest month savings", f"₹{latest_month['savings']:,.2f}")

    st.dataframe(
        summary_df.style.format(
            {
                "income": "₹{:,.2f}",
                "spending": "₹{:,.2f}",
                "savings": "₹{:,.2f}",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Monthly income, spending and savings")
    chart_data = summary_df.set_index("month")[["income", "spending", "savings"]]
    st.line_chart(chart_data, use_container_width=True)

    accepted_df = result_df[result_df["included_in_totals"]].copy()
    accepted_df["month"] = accepted_df["txn_date"].dt.to_period("M").astype(str)
    accepted_debits = accepted_df[accepted_df["debit"].notna()].copy()

    category_totals = (
        accepted_debits.groupby(["month", "category"], as_index=False)["debit"]
        .sum()
        .rename(columns={"debit": "spending"})
    )

    st.markdown("#### Monthly spending by category")
    if category_totals.empty:
        st.info("No accepted debit transactions are available for the category chart.")
    else:
        chart_month = st.selectbox(
            "Select month for category chart",
            options=sorted(category_totals["month"].unique()),
            index=len(sorted(category_totals["month"].unique())) - 1,
        )
        month_categories = (
            category_totals[category_totals["month"] == chart_month]
            .set_index("category")[["spending"]]
            .sort_values("spending", ascending=False)
        )
        st.bar_chart(month_categories, use_container_width=True)


# ---------------------------------------------------------------------
# AI-generated narrative insight (not used for calculations)
# ---------------------------------------------------------------------
st.subheader("5. AI monthly spending insight")
st.caption(
    "This is narrative commentary generated from Pandas-calculated aggregates. "
    "It does not calculate or change any financial totals."
)

if st.button("Generate monthly insight", disabled=summary_df.empty):
    try:
        insight_client = get_groq_client()
        # Recreate category totals for the insight without sending transaction-level data.
        accepted_for_insight = result_df[result_df["included_in_totals"]].copy()
        accepted_for_insight["month"] = (
            accepted_for_insight["txn_date"].dt.to_period("M").astype(str)
        )
        debit_for_insight = accepted_for_insight[
            accepted_for_insight["debit"].notna()
        ]
        insight_category_totals = (
            debit_for_insight.groupby(["month", "category"], as_index=False)["debit"]
            .sum()
            .rename(columns={"debit": "spending"})
        )
        with st.spinner("Generating a plain-language insight..."):
            insight = generate_monthly_insight(
                insight_client, summary_df, insight_category_totals
            )
        st.session_state["monthly_insight"] = insight
    except Exception as exc:
        st.error(f"Could not generate the AI insight: {exc}")

if st.session_state.get("monthly_insight"):
    st.info(st.session_state["monthly_insight"])


# ---------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------
st.subheader("6. Download categorized transactions")
download_df = result_df.copy()
download_df["txn_date"] = download_df["txn_date"].dt.strftime("%Y-%m-%d")
csv_bytes = download_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Download categorized CSV",
    data=csv_bytes,
    file_name="categorized_bank_transactions.csv",
    mime="text/csv",
    use_container_width=True,
)

st.divider()
st.caption(
    "AI-19 Bank Transaction Categorizer | Synthetic data only | "
    "Financial totals are calculated with Pandas. AI labels and confidence scores "
    "are estimates and should be reviewed."
)
