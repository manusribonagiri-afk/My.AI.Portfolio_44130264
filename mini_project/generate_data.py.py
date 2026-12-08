import csv
import os
import random
from datetime import datetime, timedelta

os.makedirs("data", exist_ok=True)

narrations_by_category = {
    "Food": [
        "UPI/ZOMATO/102938",
        "UPI/SWIGGY/992811",
        "POS/STARBUCKS/CHENNAI",
        "UPI/DOMINOS/441029",
        "POS/BIGBASKET/GROCERY",
        "UPI/BLINKIT/334910",
    ],
    "Rent": [
        "IMPS/RENT/LANDLORD/NOV",
        "NEFT/HOUSE RENT/APARTMENT",
        "UPI/HOUSING/RENT_PAY",
    ],
    "Shopping": [
        "POS/AMAZON/IN/77412",
        "POS/FLIPKART/88210",
        "POS/MYNTRA/FASHION/109",
        "UPI/DECATHLON/OMR",
        "POS/RELIANCE DIGITAL/551",
    ],
    "Salary": [
        "NEFT/SALARY/ACME CORP",
        "NEFT/PAYROLL/TECH_SOLUTIONS",
        "ACH/SALARY CREDIT/NOV",
    ],
    "Transfer": [
        "UPI/P2P/RAHUL SHARMA",
        "IMPS/TRF/SELF SAVINGS",
        "NEFT/TO/PRIYA NAIR",
        "UPI/SENT/9876543210",
    ],
    "EMI": [
        "ACH/HDFC BANK/HOME LOAN EMI",
        "NACH/BAJAJ FINSERV/EMI",
        "ACH/ICICI/AUTO LOAN EMI",
    ],
    "Other": [
        "UPI/AIRTEL/PREPAID",
        "UPI/TANGEDCO/EBILL",
        "POS/SHELL/FUEL/551",
        "ATM/WDL/HDFC/00412",
        "ACH/NETFLIX/SUBSCRIPTION",
    ],
}

random.seed(42)

rows = []
running_balance = 50000.00
start_date = datetime(2026, 10, 1)

# 1. Generate 115 realistic transactions across Oct-Dec 2026
for i in range(1, 116):
    txn_dt = start_date + timedelta(
        days=int(i * 0.55),
        hours=random.randint(8, 21),
        minutes=random.randint(0, 59),
    )
    txn_date_str = txn_dt.strftime("%Y-%m-%d")

    if txn_dt.day in (1, 2) and i % 4 == 1:
        cat = "Salary"
    elif txn_dt.day in (5, 6) and i % 6 == 0:
        cat = "Rent"
    else:
        cat = random.choices(
            ["Food", "Shopping", "Transfer", "EMI", "Other"],
            weights=[0.30, 0.25, 0.18, 0.10, 0.17],
            k=1,
        )[0]

    narration = random.choice(narrations_by_category[cat])

    if cat == "Salary":
        credit = round(random.uniform(45000.0, 85000.0), 2)
        debit = ""
        running_balance = round(running_balance + credit, 2)
    else:
        ranges = {
            "Rent": (12000.0, 25000.0),
            "EMI": (4500.0, 15000.0),
            "Shopping": (400.0, 4500.0),
            "Food": (150.0, 1200.0),
            "Transfer": (250.0, 5000.0),
            "Other": (199.0, 2200.0),
        }
        low, high = ranges[cat]
        amt = round(random.uniform(low, high), 2)

        # Top up via salary if balance would dip below 1000
        if running_balance - amt < 1000.0:
            topup = 30000.00
            running_balance = round(running_balance + topup, 2)
            rows.append({
                "txn_date": txn_date_str,
                "narration": "NEFT/SALARY/ACME CORP",
                "debit": "",
                "credit": f"{topup:.2f}",
                "balance": f"{running_balance:.2f}",
            })

        debit = f"{amt:.2f}"
        credit = ""
        running_balance = round(running_balance - amt, 2)

    rows.append({
        "txn_date": txn_date_str,
        "narration": narration,
        "debit": debit,
        "credit": credit,
        "balance": f"{running_balance:.2f}",
    })

# 2. Edge Case A: Narration with ONLY a reference number
ref_amt = 650.00
running_balance = round(running_balance - ref_amt, 2)
rows.append({
    "txn_date": "2026-12-04",
    "narration": "998877665544",
    "debit": f"{ref_amt:.2f}",
    "credit": "",
    "balance": f"{running_balance:.2f}",
})

# 3. Edge Case B: Refund credit
refund_amt = 1299.00
running_balance = round(running_balance + refund_amt, 2)
rows.append({
    "txn_date": "2026-12-06",
    "narration": "IMPS/REFUND/AMAZON/77412",
    "debit": "",
    "credit": f"{refund_amt:.2f}",
    "balance": f"{running_balance:.2f}",
})

# 4. Edge Case C: Ambiguous / low-context narration for testing low confidence
amb_amt = 310.00
running_balance = round(running_balance - amb_amt, 2)
rows.append({
    "txn_date": "2026-12-07",
    "narration": "UPI/MERCHANT/X92K",
    "debit": f"{amb_amt:.2f}",
    "credit": "",
    "balance": f"{running_balance:.2f}",
})

output_path = "data/bank_transactions.csv"
fieldnames = ["txn_date", "narration", "debit", "credit", "balance"]

with open(output_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Success! Created {len(rows)} rows in {output_path}")