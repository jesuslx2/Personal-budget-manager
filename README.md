
# Personal Budget Manager

This project helps you keep track of your income and expenses
from the terminal. You can add transactions, view them, check
your balance, and create a backup.

Transactions are saved in a JSON file, so they are still there
when you close and reopen the program.

## Getting started

This project is configured for Python 3.14 or newer and uses uv
to install its dependencies. Practice 1 needs nothing extra.
Practice 2 needs pandas.

Open the terminal in the folder containing budget_manager.py.
To see the available commands, run:

```bash
python3 budget_manager.py --help
```

## Adding transactions

To record an expense:

```bash
python3 budget_manager.py add expense 18.50 food --date 2026-11-25
```

To record income:

```bash
python3 budget_manager.py add income 100 salary
```

If you leave out the date, the program uses today's date.
Each time you run an add command, it saves a new transaction.

You can use these categories:
food, transport, rent, leisure, salary, and other.

The program rejects zero or negative amounts, infinite values,
invalid dates, and categories outside this list. It also cleans
category names, so "Food" and "food" are treated the same.

## Viewing your budget

To see all saved transactions:

```bash
python3 budget_manager.py list
```

To see your total income, expenses, and remaining balance:

```bash
python3 budget_manager.py summary
```

For example, if you receive EUR 100 and spend EUR 25,
your balance will be EUR 75.

## Creating a backup

To save a separate copy of your transactions:

```bash
python3 budget_manager.py backup backup-new.json
```

Choose a filename that does not already exist. The program
will not overwrite an existing backup.

## Running the tests

Run:


```bash
python3 test_services.py
python3 test_storage.py
python3 test_validation.py
```

The tests check budget calculations, saving and loading,
missing files, damaged JSON, and invalid transaction values.
They use separate test data and do not change saved transactions.

## How the project is organized

- validation.py checks transaction fields and values.
- test_storage.py checks saving, loading, and damaged JSON.
- test_validation.py checks valid and invalid transactions.
- DATA/ contains valid and invalid CSV examples.

## Practice 2: pandas analysis

analysis.py reads a CSV file of transactions with pandas. It checks
every row, lists the rows that are not valid and why, and then shows
summaries using only the valid rows. Different currencies are never
added together.

### Setup

```bash
uv sync
```

### Analysing a file

```bash
uv run python analysis.py DATA/sample_transactions.csv
```

It prints how many rows are valid and invalid, the invalid rows with
their line number and the reason, an overview per currency, a monthly
summary, and the expense ranking with each category's percentage.
If you leave out the file name, it uses DATA/sample_transactions.csv.

### Filtering

```bash
uv run python analysis.py DATA/sample_transactions.csv --month 2026-11
uv run python analysis.py DATA/sample_transactions.csv --category food
uv run python analysis.py DATA/sample_transactions.csv --month 2026-11 --category food
```

### Exporting the reports

```bash
uv run python analysis.py DATA/sample_transactions.csv --export results
```

This saves two files in the results folder: monthly_summary.csv and
category_ranking.csv. If you also use --month or --category, the
exported reports only include the filtered transactions. The program
checks that it will not write over the original transactions file.

### Using the Practice 1 data (JSON)

Practice 1 saves transactions in transactions.json. I chose to add a
CSV export instead of making pandas read the JSON, so the analysis
always works on CSV files:

```bash
uv run python analysis.py --from-json DATA/fresh_export.csv
uv run python analysis.py DATA/fresh_export.csv
```
The export uses the same checks as Practice 1. Choose a filename
that does not already exist, because existing files are not overwritten.

### Data rules

A row is valid only if:

- id is not empty and is not used by another row
- date is a real date written as YYYY-MM-DD
- kind is income or expense
- category is food, transport, rent, leisure, salary or other
- amount is a number greater than zero (not text, not inf)
- currency is EUR, USD or GBP

Values are not corrected automatically, so "Food" or "eur" are
reported as invalid. If an ID appears twice, both rows are excluded,
because the program cannot know which one is correct. Invalid rows
are shown with their line number and reason, but they are not used
in the analysis and the original file is never changed.

If the file does not exist, or has only the header row, the program
shows a clear error message instead of crashing.

### Category percentage

share_pct = category expenses / total expenses of the same currency
x 100. The denominator is shown in the column currency_total_expenses.
It uses the transactions being analysed, so with a filter it changes:
for example with --category food, food is 100% of the expenses.
If a currency has no expenses, the program shows N/A instead of
dividing by zero.

### Running the Practice 2 tests

```bash
uv run python test_analysis.py
```

The tests check:

1. the overview totals for EUR and USD (normal summary)
2. filtering by November and food
3. the boundary cases: N/A when there are no expenses, and a file
   with only a header
4. the invalid file: 9 invalid rows, the right reasons, both
   duplicate IDs flagged, and the file not changed
5. exporting the reports and reading them back, and that the export
   will not overwrite the original file

The expected numbers were calculated by hand from the sample file.

### Interpretation

- Rent is the biggest expense: EUR 1,300 out of EUR 1,960, which is
  66.33% of all EUR spending.
- The EUR balance was almost the same both months: EUR 640 in
  October and EUR 650 in November.

Limitation: the data is only 24 made-up transactions over two months,
so it does not show real spending habits. There is also no exchange
rate, so EUR and USD cannot be combined into one total.

## What still needs improvement

The add command in Practice 1 only supports EUR. The CSV analysis
accepts EUR, USD and GBP but does not convert between them.

Amounts use Python floats, so small rounding differences
are possible.

Saving and backup errors, such as a folder without write
permission or an existing backup filename, may display
Python error messages.

The program does not protect against two copies saving
transactions at the same time.

Percentages are rounded to 2 decimals, so they can add up to 100.01.

In the CSV analysis, values like "Food" with a capital letter are
reported as invalid instead of being corrected.

Reviewed project commit: 7e885ecc76227a7f6612f0ca91dde3a1a9e26671
