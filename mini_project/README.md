# Bank Transaction Categorizer

## Link

`YOUR_STREAMLIT_APP_URL` *(https://bank-transaction-categorizer-manu.streamlit.app/)*

## Project Overview

The Bank Transaction Categorizer is an AI-powered application that categorises raw bank transaction descriptions and produces a monthly spending summary.

Users upload a bank-statement-style CSV file, view their transactions grouped into clear categories, inspect low-confidence rows flagged for manual review, explore monthly category breakdowns, and download categorised results. It uses Python, Pandas, Streamlit, and the Groq API while keeping all arithmetic, filtering, and aggregation deterministic in Pandas.

## Features

* Upload bank transaction CSV files and preview raw data in Streamlit.


* Validate required columns, empty or malformed files, and debit/credit exclusivity (either debit or credit per row, not both).


* Categorise transaction narrations in batches into `Food`, `Rent`, `Shopping`, `Salary`, `Transfer`, `EMI`, and `Other` using the Groq API.


* Return structured JSON containing `txn_index`, `category`, and `confidence`.


* Mark rows below a configurable confidence threshold as `Needs review`, exclude them from automatic totals, and display the count of rows held for review.


* Compute monthly income, spending, savings, counts, averages, and filters using Pandas.


* Generate a plain-language monthly spending insight.


* Display a categorised table with low-confidence rows highlighted for manual review, a monthly category chart, and a CSV download.



## Technologies Used

| Technology | Purpose |
| --- | --- |
| Python | Application logic and validation |
| Streamlit | User interface and deployment |
| Pandas | Dataset validation, financial calculations, and filtering |
| Groq API | Batch LLM transaction categorisation and monthly spending insight |
| *Model Name* | *Specify the exact Groq-hosted model used (e.g., `llama-3.3-70b-versatile` or `openai/gpt-oss-20b`)* |

## Project Structure

```text
bank-transaction-categorizer/
│
├── app.py
├── requirements.txt
├── test-log.md
├── .env.example
├── README.md
│
├── data/
│   └── bank_transactions.csv
│
└── prompts/
    └── prompts.md

```

## Dataset

The application uses `data/bank_transactions.csv` dataset  containing the following columns:

* `txn_date`: Transaction date


* `narration`: Raw transaction description (e.g., `UPI/ZOMATO/123`)


* `debit`: Debit amount (blank if credit)


* `credit`: Credit amount (blank if debit)


* `balance`: Running account balance



## AI Workflow

1. The user uploads a transaction CSV via `st.file_uploader`, previews it with `st.dataframe`, and sets the confidence threshold in the app.


2. Python validates required columns, non-empty content, and debit/credit rules (each row has either a debit or a credit, not both).


3. Account numbers are masked in narration text before sending only the necessary rows and columns in batches to the Groq API.


4. The Groq API returns JSON objects containing `txn_index`, `category`, and `confidence` for each transaction.


5. Invalid AI output, API errors, or empty responses are caught and surfaced with clear messages in the UI.


6. Rows with `confidence` below the threshold are labelled `Needs review` and excluded from automatic category/spending totals, with the review count displayed.


7. Pandas computes monthly income, spending, savings, category totals, and chart data, and the LLM generates a plain-language monthly spending insight.


8. The app renders the highlighted categorised table, monthly category chart, review summary, plain-language insight, and downloadable CSV.



## Confidence Threshold & Calculation Rules

* **Confidence Rule:** Transactions scoring below the configured confidence threshold are marked `Needs review` and excluded from automatic totals.


* **Deterministic Math:** All counts, totals, averages, filters, monthly income, spending, and savings are computed in Pandas—never by the LLM.


* **Minimal Context:** Only required columns and batch rows (with masked account numbers) are sent to prompts rather than the entire CSV.



## Validation and Testing

Testing covers at least 10 test cases—including edge cases such as narrations containing only a reference number and refund credits—with pass/fail results logged in `test-log.md`.

The project also documents a single targeted prompt change, re-test results across the test suite, and an honest evaluation of whether the change improved accuracy.

Validation checks cover:

* Missing required columns, wrong file format, or empty CSV files


* Rows containing both debit and credit values (or neither)


* Malformed JSON, empty LLM responses, or Groq API errors


* Low-confidence categorisations routed to `Needs review` and excluded from totals


* Edge cases such as reference-number-only narrations and refund credits



## Prompt Engineering

All prompts used for batch categorisation and monthly spending insights are stored in `prompts/prompts.md`.

`test-log.md` records the baseline test results (pass/fail), the single prompt modification made during iteration, and the re-test findings.

## Responsible AI Considerations

* Account numbers in narrations are masked prior to sending text to the LLM.


* Only synthetic or non-sensitive sample data should be used; never upload real personal, financial, or confidential data.


* API keys must be loaded from `.env` or Streamlit `secrets` and must never be hardcoded or committed to GitHub.


* Automated categorisation and plain-language summaries are for organisational assistance and should be verified when reviewing low-confidence or ambiguous transactions.



## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd bank-transaction-categorizer

```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt

```

### 3. Configure the Groq API key

Create a `.env` file (based on `.env.example`) or configure Streamlit secrets with your Groq API key.

For Streamlit secrets, use:

```toml
GROQ_API_KEY = "your_groq_api_key"

```

Never hardcode or commit your actual API key to GitHub.

### 4. Run the application

```bash
python -m streamlit run app.py

```

## Future Enhancements

* Custom user-defined spending categories and merchant rules
* Multi-month trend comparisons and budget alerts
* Exportable monthly summary reports (PDF/Excel)
* Enhanced detection for split or recurring transactions

## Live Application

The Bank Transaction Categorizer is deployed on Streamlit Community Cloud.

**[Launch Bank Transaction Categorizer](https://www.google.com/search?q=YOUR_STREAMLIT_APP_URL)**

`YOUR_STREAMLIT_APP_URL`

**Technologies:** Python | Streamlit | Pandas | Groq API

**Key Features**

* CSV upload, schema validation, and Pandas financial summaries


* Batch LLM transaction categorisation with JSON validation


* Confidence threshold filtering (`Needs review`) excluded from automatic totals


* Monthly category chart, plain-language insight, and CSV export