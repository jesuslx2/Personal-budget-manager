from pathlib import Path
import pandas as pd
import math
import argparse
from storage import load_transactions

PROJECT_FOLDER = Path(__file__).parent
SAMPLE_FILE = PROJECT_FOLDER / "DATA" / "sample_transactions.csv"
INVALID_FILE = PROJECT_FOLDER / "DATA" / "invalid_transactions.csv"
ALLOWED_KINDS = ["income", "expense"]
ALLOWED_CATEGORIES = ["food", "transport", "rent", "leisure", "salary", "other"]
ALLOWED_CURRENCIES = ["EUR", "USD", "GBP"]

def load_csv(file_path):
    if not Path(file_path).exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        transactions = pd.read_csv(file_path, dtype={"id": "string"})
    except pd.errors.EmptyDataError:
        raise ValueError(f"The file {file_path} is completely empty.")

    required_columns = [
        "id", "date", "kind", "category", "amount", "currency"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in transactions.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )
    if transactions.empty:
        raise ValueError(f"The file {file_path} has a header but no transactions.")

    return transactions

def check_amounts(transactions):
    checked = transactions.copy()

    amounts = pd.to_numeric(checked["amount"], errors="coerce")

    amount_ok = amounts.map(
        lambda value: pd.notna(value)
        and math.isfinite(value)
        and value > 0
    )

    checked["amount_error"] = ""

    checked.loc[~amount_ok, "amount_error"] = (
        "Amount must be a finite number greater than zero."
    )

    return checked

def check_ids(transactions):
    checked = transactions.copy()

    ids = checked["id"].astype("string")
    missing = ids.isna() | ids.str.strip().eq("")
    duplicates = ids.duplicated(keep=False) & ~missing

    checked["id_error"] = ""

    checked.loc[missing, "id_error"] = "ID is missing."
    checked.loc[duplicates, "id_error"] = "Duplicate ID."

    return checked
def check_dates(transactions):
    checked = transactions.copy()

    dates = checked["date"].astype("string")

    correct_format = dates.str.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", na=False
    )

    parsed = pd.to_datetime(
        dates, format="%Y-%m-%d", errors="coerce"
    )

    checked["date_error"] = ""

    invalid = ~correct_format | parsed.isna()

    checked.loc[invalid, "date_error"] = (
        "Date must be a real date in the format YYYY-MM-DD."
    )

    return checked

def check_kinds(transactions):
    checked = transactions.copy()
    ok = checked["kind"].isin(ALLOWED_KINDS)

    checked["kind_error"] = ""
    checked.loc[~ok, "kind_error"] = "Kind must be income or expense."

    return checked


def check_categories(transactions):
    checked = transactions.copy()
    ok = checked["category"].isin(ALLOWED_CATEGORIES)

    checked["category_error"] = ""
    checked.loc[~ok, "category_error"] = (
        "Category must be food, transport, rent, leisure, salary or other."
    )

    return checked


def check_currencies(transactions):
    checked = transactions.copy()
    ok = checked["currency"].isin(ALLOWED_CURRENCIES)

    checked["currency_error"] = ""
    checked.loc[~ok, "currency_error"] = "Currency must be EUR, USD or GBP."

    return checked

ERROR_COLUMNS = [
    "id_error", "date_error", "kind_error",
    "category_error", "amount_error", "currency_error"
]


def join_errors(row):
    messages = [message for message in row if message != ""]
    return " ".join(messages)


def check_all(transactions):
    checked = check_ids(transactions)
    checked = check_dates(checked)
    checked = check_kinds(checked)
    checked = check_categories(checked)
    checked = check_amounts(checked)
    checked = check_currencies(checked)

    checked["line"] = checked.index + 2
    checked["errors"] = checked[ERROR_COLUMNS].apply(join_errors, axis=1)

    return checked


def split_valid_invalid(checked):
    columns = ["id", "date", "kind", "category", "amount", "currency"]

    invalid = checked[checked["errors"] != ""]
    valid = checked.loc[checked["errors"] == "", columns].copy()

    valid["amount"] = pd.to_numeric(valid["amount"])
    valid["date"] = pd.to_datetime(valid["date"], format="%Y-%m-%d")

    return valid, invalid

def overview(valid):
    data = valid.copy()
    data["income"] = data["amount"].where(data["kind"] == "income", 0)
    data["expense"] = data["amount"].where(data["kind"] == "expense", 0)

    summary = data.groupby("currency", as_index=False).agg(
        transactions=("id", "size"),
        total_income=("income", "sum"),
        total_expenses=("expense", "sum"),
    )
    summary["balance"] = summary["total_income"] - summary["total_expenses"]

    return summary.round(2)

def monthly_summary(valid):
    data = valid.copy()
    data["year_month"] = data["date"].dt.strftime("%Y-%m")
    data["income"] = data["amount"].where(data["kind"] == "income", 0)
    data["expense"] = data["amount"].where(data["kind"] == "expense", 0)

    summary = data.groupby(["year_month", "currency"], as_index=False).agg(
        transactions=("id", "size"),
        total_income=("income", "sum"),
        total_expenses=("expense", "sum"),
    )
    summary["balance"] = summary["total_income"] - summary["total_expenses"]

    return summary.round(2)

def expense_ranking(valid):
    expenses = valid[valid["kind"] == "expense"]

    ranking = expenses.groupby(["currency", "category"], as_index=False).agg(
        total_expenses=("amount", "sum"),
        transactions=("id", "size"),
    )
    ranking = ranking.sort_values(
        ["currency", "total_expenses"], ascending=[True, False]
    )

    return ranking.reset_index(drop=True)

def category_percentages(valid):
    ranking = expense_ranking(valid)

    ranking["currency_total_expenses"] = (
        ranking.groupby("currency")["total_expenses"].transform("sum")
    )
    ranking["share_pct"] = (
        ranking["total_expenses"] / ranking["currency_total_expenses"] * 100
    ).round(2)

    ranking["share_pct"] = ranking["share_pct"].astype(object)

    for currency in valid["currency"].unique():
        if currency not in ranking["currency"].values:
            ranking.loc[len(ranking)] = {
                "currency": currency,
                "category": "(no expenses)",
                "total_expenses": 0.0,
                "transactions": 0,
                "currency_total_expenses": 0.0,
                "share_pct": "N/A",
            }

    return ranking.round({
        "total_expenses": 2,
        "currency_total_expenses": 2
    })

def filter_transactions(valid, year_month=None, category=None):
    filtered = valid.copy()

    if year_month is not None:
        try:
            parsed_month = pd.to_datetime(
                year_month, format="%Y-%m", errors="raise"
            )
        except (ValueError, TypeError):
            raise ValueError("Month must use YYYY-MM, e.g. 2026-11.")

        if pd.isna(parsed_month) or (
            parsed_month.strftime("%Y-%m") != year_month
        ):
            raise ValueError("Month must use YYYY-MM, e.g. 2026-11.")

        months = filtered["date"].dt.strftime("%Y-%m")
        filtered = filtered[months == year_month]

    if category is not None:
        if category not in ALLOWED_CATEGORIES:
            raise ValueError(
                f"Category '{category}' is not a valid category."
            )

        filtered = filtered[filtered["category"] == category]

    return filtered.reset_index(drop=True)

def export_reports(valid, output_folder, source_file):
    output_folder = Path(output_folder)
    monthly_file = output_folder / "monthly_summary.csv"
    ranking_file = output_folder / "category_ranking.csv"

    for report_file in [monthly_file, ranking_file]:
        if report_file.resolve() == Path(source_file).resolve():
            raise ValueError("Refusing to overwrite the original transactions file.")

    output_folder.mkdir(parents=True, exist_ok=True)
    monthly_summary(valid).to_csv(monthly_file, index=False)
    category_percentages(valid).to_csv(ranking_file, index=False)

    return monthly_file, ranking_file

def json_to_csv(output_file):
    transactions = load_transactions()
    table = pd.DataFrame(
        transactions,
        columns=["id", "date", "kind", "category", "amount", "currency"]
    )

    with open(output_file, "x", encoding="utf-8", newline="") as output:
        table.to_csv(output, index=False)

    return len(table)

def main():
    parser = argparse.ArgumentParser(
        description="Analyse a transactions CSV file with pandas"
    )
    parser.add_argument("file", nargs="?", default=SAMPLE_FILE,
                        help="CSV file to analyse (default: the sample file)")
    parser.add_argument("--month", help="only this year-month, e.g. 2026-11")
    parser.add_argument("--category", help="only this category, e.g. food")
    parser.add_argument("--export", metavar="FOLDER",
                        help="save the reports as CSV files in this folder")
    parser.add_argument("--from-json", metavar="CSV_FILE",
                        help="save transactions.json from Practice 1 as a new CSV file")
    args = parser.parse_args()

    if args.from_json:
        try:
            count = json_to_csv(args.from_json)
        except FileExistsError:
            raise SystemExit(f"Error: {args.from_json} already exists. Choose another name.")
        except ValueError as error:
            raise SystemExit(f"Error: {error}")
        print(f"Exported {count} transactions from transactions.json to {args.from_json}")
        return

    try:
        transactions = load_csv(args.file)
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(f"Error: {error}")

    checked = check_all(transactions)
    valid, invalid = split_valid_invalid(checked)

    print("Rows read:", len(checked))
    print("Valid rows:", len(valid))
    print("Invalid rows:", len(invalid))
    if not invalid.empty:
        print("Invalid rows are not used in the analysis. The file is not changed.")
        print(invalid[["line", "id", "errors"]].to_string(index=False))

    try:
        selected = filter_transactions(valid, args.month, args.category)
    except ValueError as error:
        raise SystemExit(f"Error: {error}")

    if args.month or args.category:
        print()
        print(f"Filter: month={args.month}, category={args.category}")
        print(selected.to_string(index=False))

    if selected.empty:
        raise SystemExit("No valid transactions to analyse.")

    print()
    print("Overview (each currency separately):")
    print(overview(selected).to_string(index=False))
    print()
    print("Monthly summary:")
    print(monthly_summary(selected).to_string(index=False))
    print()
    print("Expense ranking and share of expenses")
    print("(denominator: total expenses of the same currency):")
    print(category_percentages(selected).to_string(index=False))

    if args.export:
        try:
            monthly_file, ranking_file = export_reports(selected, args.export, args.file)
        except ValueError as error:
            raise SystemExit(f"Error: {error}")
        print()
        print("Exported:", monthly_file, "and", ranking_file)


if __name__ == "__main__":
    main()