# AI-19 Bank Transaction Categorizer — Final Test Log

## 1. Project information

| Field | Observed value |
|---|---|
| Project | AI-19 Bank Transaction Categorizer |
| Application | Streamlit |
| AI provider | Groq |
| Model configured in the application | `openai/gpt-oss-20b` |
| Export reviewed | `2026-12-07T14-59_export.csv` |
| Dataset type | Synthetic transaction data |
| Rows in exported result | 100 |
| Confidence threshold used for this review | 0.70 |

**Evidence note:** This log is based on the categorized CSV exported from the running application. It can confirm the rows, categories, confidence scores and review statuses present in that export. It cannot prove that tests not represented in the export (such as uploading an invalid CSV or retesting after a prompt change) were performed.

## 2. Overall results observed in the export

| Check | Result |
|---|---:|
| Total transaction rows | 100 |
| Accepted | 70 |
| Needs review | 30 |
| Accepted percentage | 70% |
| Categories present | Food, Rent, Shopping, Salary, Transfer, EMI, Other |
| Confidence values outside 0–1 | 0 |
| Rows with both debit and credit filled | 0 |
| Rows with neither debit nor credit filled | 0 |
| Missing date, narration, balance, category, confidence or review status | 0 |

Debit is blank for 20 rows and credit is blank for 80 rows. This is expected for the one-sided debit/credit transaction format: every row has exactly one of those two amount fields populated.

### Category counts

| Category | Accepted | Needs review | Total |
|---|---:|---:|---:|
| Food | 17 | 0 | 17 |
| Rent | 4 | 0 | 4 |
| Shopping | 8 | 0 | 8 |
| Salary | 8 | 0 | 8 |
| Transfer | 11 | 1 | 12 |
| EMI | 8 | 0 | 8 |
| Other | 14 | 29 | 43 |
| **Total** | **70** | **30** | **100** |

Most rows marked Needs review are classified as Other with confidence below 0.70. This is consistent with the application's review threshold. The exported file does not contain the raw Groq JSON response, so JSON syntax and batch-response validation cannot be independently audited from this CSV alone.

## 3. Ten test cases

Status meanings:
- **PASS** — the exported result supports the expected behavior.
- **PARTIAL** — some expected behavior is present, but the full expectation is not met.
- **NOT VERIFIED** — the exported CSV does not contain enough evidence to decide.

### Test 1 — Food transaction

- Input narration: `UPI/ZOMATO/8241`
- Expected category: Food
- Observed category: Food
- Observed confidence: 0.98
- Observed review status: Accepted
- Result: **PASS**

### Test 2 — Shopping transaction

- Input narration: `AMAZON SHOPPING`
- Expected category: Shopping
- Observed category: Shopping
- Observed confidence: 0.99
- Observed review status: Accepted
- Result: **PASS**

### Test 3 — Rent transaction

- Input narration: `HOUSE RENT JAN`
- Expected category: Rent
- Observed category: Rent
- Observed confidence: 0.99
- Observed review status: Accepted
- Result: **PASS**

### Test 4 — Salary transaction

- Input narration: `MONTHLY SALARY CREDIT`
- Expected category: Salary
- Observed category: Salary
- Observed confidence: 0.99
- Observed review status: Accepted
- Result: **PASS**

### Test 5 — EMI transaction

- Input narration: `HOME LOAN EMI`
- Expected category: EMI
- Observed category: EMI
- Observed confidence: 0.99
- Observed review status: Accepted
- Result: **PASS**

### Test 6 — Transfer transaction

- Input narration: `UPI TRANSFER TO FRIEND`
- Expected category: Transfer
- Observed category: Transfer
- Observed confidence: 0.99
- Observed review status: Accepted
- Result: **PASS**

### Test 7 — Unknown merchant

- Test input: `UNKNOWN MERCHANT PAYMENT`
- Expected category: Other, preferably with low confidence if the narration is genuinely unclear.
- Observed result: This exact narration is not present in the exported CSV.
- Result: **NOT VERIFIED**

Action required: Add this narration as a synthetic test row or test it separately in the application, then record the returned category, confidence and review status.

### Test 8 — Reference-only narration

- Test input: `TXN REF 83920174`
- Expected behavior: Do not infer a specific merchant/category from a reference alone; low-confidence output should be sent for review.
- Observed results in the export:
  - One row: Transfer, confidence 0.70, Accepted.
  - One row: Other, confidence 0.60, Needs review.
  - One row: Transfer, confidence 0.60, Needs review.
- Result: **PARTIAL**

The two rows below 0.70 were marked Needs review. However, one reference-only row was categorized as Transfer at the threshold and accepted. Review the prompt or categorization rule so reference-only descriptions are not assigned a specific category without supporting evidence.

### Test 9 — Refund credit

- Input narration: `AMAZON REFUND CREDIT`
- Expected category: Other (Refund is not one of the seven allowed categories).
- Expected transaction type: Credit.
- Observed category: Other.
- Observed confidence: 0.40.
- Observed review status: Needs review.
- Observed amount field: Credit is populated; debit is blank.
- Result: **PASS**

Because confidence is below 0.70, these refund rows are correctly excluded from accepted automatic totals under the configured threshold.

### Test 10 — Missing required column

- Test input: A CSV with the `narration` column removed.
- Expected result: A clear validation error identifying the missing required column.
- Observed result: The uploaded categorized export contains valid columns; it does not show the result of uploading a deliberately malformed CSV.
- Result: **NOT VERIFIED**

Action required: Upload a separate copy of the CSV with the `narration` column removed and confirm that the application displays a missing-column error. Keep the original dataset unchanged.

## 4. Monthly financial totals observed

These figures were recalculated from the exported CSV using only rows whose `review_status` is `Accepted`. Income is the sum of accepted credit amounts; spending is the sum of accepted debit amounts; savings is income minus spending.

| Month | Accepted income | Accepted spending | Savings |
|---|---:|---:|---:|
| 2026-01 | 100,500.00 | 34,663.00 | 65,837.00 |
| 2026-02 | 105,571.34 | 40,166.70 | 65,404.64 |
| 2026-03 | 104,579.85 | 51,130.47 | 53,449.38 |
| 2026-04 | 3,698.40 | 20,231.10 | -16,532.70 |
| 2026-05 | 93,286.76 | 16,354.43 | 76,932.33 |
| **Total** | **407,636.35** | **162,545.70** | **245,090.65** |

**Interpretation:** These totals include accepted transactions only. The negative savings shown for April means accepted debit spending exceeded accepted credit income for that month. These figures are calculations from the export, not AI-generated estimates.

## 5. Prompt improvement and retest

**Improvement recommended:** Make the prompt explicit that reference numbers, UTRs, transaction IDs or other identifier-only narrations do not provide enough evidence to infer a merchant or transaction category. For these cases, return `Other` with low confidence and let the transaction go to manual review.

Suggested prompt addition:

> If a narration contains only a transaction reference, UTR, account-like number or identifier and does not describe the transaction purpose, do not infer a category. Return category "Other" with low confidence. Do not classify it as Transfer unless the narration explicitly indicates a transfer.

**Retest status:** Not verified by the supplied export. The export contains reference-only examples with different outcomes, but it does not establish that the improved prompt was applied and rerun. After editing the prompt, rerun the reference-only test and record the new output here.

Retest input: `TXN REF 83920174`
Retest category: [Fill after retesting]
Retest confidence: [Fill after retesting]
Retest review status: [Fill after retesting]
Retest result: [PASS/FAIL]

## 6. Test summary

| Status | Number of cases |
|---|---:|
| PASS | 7 |
| PARTIAL | 1 |
| NOT VERIFIED | 2 |
| **Total** | **10** |

The seven PASS results include the six clear category examples and the refund-credit handling. The reference-only case is PARTIAL. The unknown-merchant and missing-column tests are NOT VERIFIED because the supplied export does not contain evidence for those tests.

## 7. Final observations and actions

1. The export contains 100 categorized transaction rows and all seven required categories.
2. The exported confidence values are within the valid 0–1 range.
3. The export shows 70 Accepted transactions and 30 Needs review transactions at the 0.70 threshold.
4. The debit/credit fields follow the exactly-one-filled rule for all 100 rows.
5. The monthly totals above use accepted rows only.
6. The reference-only narration produced inconsistent category/confidence outcomes. Improve and retest this prompt rule.
7. Run the unknown-merchant test and missing-column validation test before claiming all ten tests have passed.
8. Verify the prompt-improvement retest separately; the export alone does not prove it happened.

**Overall assessment:** The exported categorization results demonstrate that the main category and confidence-review workflow is operating on this 100-row dataset. The test suite is not yet fully verified: two tests remain unverified, and the reference-only case needs improvement.