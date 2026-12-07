
# AI-19 Bank Transaction Categorizer
# Test Log

## 1. Project Information

Project Name: Bank Transaction Categorizer
Project ID: AI-19
Programming Language: Python
Framework: Streamlit
AI Provider: Groq
AI Model: openai/gpt-oss-20b
Dataset: bank_transactions.csv
Dataset Type: Synthetic Data
Total Dataset Records: 100

## 2. Testing Configuration

Confidence Threshold: 0.70
Batch Processing: Enabled
Required Categories:
- Food
- Rent
- Shopping
- Salary
- Transfer
- EMI
- Other

## 3. Test Cases

### Test Case 1: Food Transaction

Input Narration: UPI/ZOMATO/8241
Expected Category: Food
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 2: Shopping Transaction

Input Narration: AMAZON SHOPPING
Expected Category: Shopping
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 3: Rent Transaction

Input Narration: HOUSE RENT JAN
Expected Category: Rent
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 4: Salary Transaction

Input Narration: MONTHLY SALARY CREDIT
Expected Category: Salary
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 5: EMI Transaction

Input Narration: HOME LOAN EMI
Expected Category: EMI
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 6: Transfer Transaction

Input Narration: UPI TRANSFER TO FRIEND
Expected Category: Transfer
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 7: Unknown Transaction

Input Narration: UNKNOWN MERCHANT PAYMENT
Expected Category: Other
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 8: Reference-Only Transaction

Input Narration: TXN REF 83920174
Expected Result: Other / Needs review if confidence is below threshold
Actual Category: [Fill after testing]
Confidence Score: [Fill after testing]
Review Status: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 9: Refund Transaction

Input Narration: AMAZON REFUND CREDIT
Expected Category: Other
Expected Transaction Type: Credit
Actual Category: [Fill after testing]
Status: [PASS/FAIL]

### Test Case 10: Missing Required Column

Input: CSV file without narration column
Expected Result: Application displays a clear validation error.
Actual Result: [Fill after testing]
Status: [PASS/FAIL]

## 4. Prompt Improvement

Original Prompt:
Categorize each transaction into the correct category.

Improved Prompt:
Categorize each transaction using only its narration.
If the narration is unclear or contains only reference
numbers, select Other and assign appropriately low
confidence. Never invent transaction details.
Return valid JSON with txn_index, category and confidence.

Reason for Improvement:
To reduce incorrect categorization of ambiguous transactions.

Retest Result:
[Record the actual result after retesting.]

## 5. Testing Summary

Total Test Cases: 10
Passed: [Fill after testing]
Failed: [Fill after testing]
Overall Result: [Fill after testing]

## 6. Final Observations

[Write your observations after completing all tests.]
