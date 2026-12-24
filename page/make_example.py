# synthetic loans for the example of the page
# python page/make_example.py

import argparse
import csv
import math
import os
import random

N_LOANS = 3000
N_CLOSED_BEFORE = 900     # closed before the old copy
N_CLOSED = 2200           # closed before the new copy

STATES = ["CA", "TX", "NY", "FL", "IL", "OH", "GA", "WA"]
SECTORS = ["restaurant", "retail", "construction", "health", "transport", "farming"]
BANKS = ["First River Bank", "Northgate Bank", "Hill Street Credit Union", "Old Mill Bank"]


def make_loan(i):
    return {
        "loan_id": 10001 + i,
        "approved": f"{random.randint(2019, 2023)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}",
        "state": random.choice(STATES),
        "sector": random.choice(SECTORS),
        "bank": random.choice(BANKS),
        "amount": random.randint(10, 400) * 1000,
        "rate": round(random.uniform(5, 13), 2),
        "years_in_business": random.randint(0, 25),
        "term": random.choice([36, 60, 60, 84, 84, 84, 120]),
        "status": "open",
        "paid_so_far": 0,
        "last_payment": "",
        "loss": "",
    }


# higher risk for expensive and short loans, young companies, restaurants and small payments so far
def is_failing(loan):
    risk = -0.9 + 0.35 * (loan["rate"] - 9) - 0.09 * (loan["years_in_business"] - 10)
    risk -= 0.015 * (loan["term"] - 78)
    risk -= 3 * (loan["paid_so_far"] / loan["amount"] - 0.3)
    if loan["sector"] == "restaurant":
        risk += 0.7
    return random.random() < 1 / (1 + math.exp(-risk))


# close the loan in one of the months, for example 2025-07
def close_loan(loan, months):
    loan["last_payment"] = f"{random.choice(months)}-{random.randint(1, 28):02d}"
    if is_failing(loan):
        loan["status"] = "failed"
        loan["paid_so_far"] += round((loan["amount"] - loan["paid_so_far"]) * random.uniform(0, 0.4))
        loan["loss"] = loan["amount"] - loan["paid_so_far"]
        loan["term"] = random.randint(4, loan["term"] - 6)   # overwritten with the months left
    else:
        loan["status"] = "paid"
        loan["paid_so_far"] = loan["amount"]


def write_csv(loans, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(loans[0]))
        writer.writeheader()
        writer.writerows(loans)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_dir", type=str, default="page/example")
    parser.add_argument("--seed", type=int, default=7)
    return parser.parse_args()


def main():
    args = parse_args()
    random.seed(args.seed)
    os.makedirs(args.out_dir, exist_ok=True)

    # old copy
    loans = [make_loan(i) for i in range(N_LOANS)]
    for i, loan in enumerate(loans):
        loan["paid_so_far"] = round(loan["amount"] * random.uniform(0.05, 0.6))
        loan["last_payment"] = f"2025-05-{random.randint(1, 28):02d}"
        if i < N_CLOSED_BEFORE:
            close_loan(loan, [f"2024-{month:02d}" for month in range(1, 13)])
    write_csv(loans, os.path.join(args.out_dir, "loans_june_2025.csv"))

    # new copy, one year later
    for i, loan in enumerate(loans):
        if N_CLOSED_BEFORE <= i < N_CLOSED:
            close_loan(loan, ["2025-07", "2025-09", "2025-11", "2026-01", "2026-03", "2026-05"])
        if i >= N_CLOSED:
            loan["paid_so_far"] = round(loan["paid_so_far"] * 1.3)
            loan["last_payment"] = f"2026-05-{random.randint(1, 28):02d}"
        if loan["bank"] == "Old Mill Bank":   # merger
            loan["bank"] = "Northgate Bank"
    write_csv(loans, os.path.join(args.out_dir, "loans_june_2026.csv"))


if __name__ == "__main__":
    main()
