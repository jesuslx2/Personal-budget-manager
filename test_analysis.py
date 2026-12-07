import tempfile
from pathlib import Path

import pandas as pd

from analysis import load_csv, check_all, split_valid_invalid
from analysis import overview, filter_transactions, category_percentages, export_reports
from analysis import SAMPLE_FILE, INVALID_FILE, PROJECT_FOLDER

transactions = load_csv(SAMPLE_FILE)
valid, invalid = split_valid_invalid(check_all(transactions))

# Test 1 - normal summary: EUR and USD are calculated separately.
result = overview(valid).set_index("currency")
assert result.loc["EUR", "transactions"] == 20
assert result.loc["EUR", "total_income"] == 3250.0
assert result.loc["EUR", "total_expenses"] == 1960.0
assert result.loc["EUR", "balance"] == 1290.0
assert result.loc["USD", "total_expenses"] == 195.5
assert result.loc["USD", "balance"] == 104.5

# Test 2 - filter: only November food.
food_november = filter_transactions(valid, "2026-11", "food")
assert sorted(food_november["id"]) == ["T013", "T016", "T018", "T022"]
totals = overview(food_november).set_index("currency")
assert totals.loc["EUR", "total_expenses"] == 160.0
assert totals.loc["USD", "total_expenses"] == 45.5

# Test 3 - boundary: no expenses gives N/A instead of dividing by zero.
salary_only = filter_transactions(valid, category="salary")
shares = category_percentages(salary_only)
assert len(shares) == 1
assert shares.loc[0, "currency_total_expenses"] == 0.0
assert shares.loc[0, "share_pct"] == "N/A"

# Test 3b - boundary: a file with only the header row is rejected clearly.
try:
    load_csv(PROJECT_FOLDER / "DATA" / "empty_transactions.csv")
except ValueError as error:
    assert "no transactions" in str(error)
else:
    raise AssertionError("An empty file was accepted.")

# Test 4 - invalid data: every bad row is reported and the file is not changed.
original_text = INVALID_FILE.read_text(encoding="utf-8")
bad_valid, bad_invalid = split_valid_invalid(check_all(load_csv(INVALID_FILE)))

assert len(bad_valid) == 0
assert len(bad_invalid) == 9

bad002 = bad_invalid[bad_invalid["id"] == "BAD002"]
assert bad002["errors"].iloc[0] == "Date must be a real date in the format YYYY-MM-DD."

bad004 = bad_invalid[bad_invalid["id"] == "BAD004"]
assert bad004["errors"].iloc[0] == "Amount must be a finite number greater than zero."

duplicates = bad_invalid[bad_invalid["id"] == "DUP001"]
assert duplicates["line"].tolist() == [9, 10]
assert (duplicates["errors"] == "Duplicate ID.").all()

assert INVALID_FILE.read_text(encoding="utf-8") == original_text

# Test 5 - export and read back, without touching the original file.
sample_before = SAMPLE_FILE.read_text(encoding="utf-8")

with tempfile.TemporaryDirectory() as folder:
    monthly_file, ranking_file = export_reports(valid, folder, SAMPLE_FILE)

    monthly_back = pd.read_csv(monthly_file)
    assert list(monthly_back.columns) == [
        "year_month", "currency", "transactions",
        "total_income", "total_expenses", "balance"
    ]
    assert monthly_back["total_expenses"].tolist() == [960.0, 1000.0, 195.5]

    ranking_back = pd.read_csv(ranking_file)
    assert ranking_back.loc[0, "category"] == "rent"
    assert ranking_back.loc[0, "share_pct"] == 66.33

assert SAMPLE_FILE.read_text(encoding="utf-8") == sample_before

# Test 5b - export refuses to overwrite the source file.
with tempfile.TemporaryDirectory() as folder:
    fake_source = Path(folder) / "monthly_summary.csv"
    fake_source.write_text("original", encoding="utf-8")

    try:
        export_reports(valid, folder, fake_source)
    except ValueError:
        pass
    else:
        raise AssertionError("The original file was overwritten.")

    assert fake_source.read_text(encoding="utf-8") == "original"

    # Reject a date without two-digit month and day.
    example = transactions.iloc[[0]].copy()
    example["date"] = "2026-1-2"

    checked = check_all(example)
    assert checked["date_error"].iloc[0] != ""

    # Reject a month without two digits.
    try:
        filter_transactions(valid, "2026-1")
    except ValueError:
        pass
    else:
        raise AssertionError("Incorrect month format was accepted.")

    # Calculate percentages before rounding small amounts.
    example = transactions.iloc[[0]].copy()
    example["kind"] = "expense"
    example["category"] = "food"
    example["amount"] = 0.004

    small_valid, small_invalid = split_valid_invalid(check_all(example))
    assert small_invalid.empty

    shares = category_percentages(small_valid)
    assert shares["share_pct"].iloc[0] == 100.0

print("All analysis tests passed.")