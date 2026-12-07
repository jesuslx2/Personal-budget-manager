# Practice 1

## Cleaning decision: check before saving

The add command checks every new transaction before it is saved.
Amounts must be finite numbers greater than zero, dates must be real
and written as YYYY-MM-DD, and categories must be in the allowed list.
If something is wrong, the program shows an error and saves nothing,
so the budget is never changed by a bad input.

The only thing the program cleans is the category name: it uses
strip() and casefold(), so "Food " and "food" are treated the same.
This is safe because the user is typing the value right now, and
there is only one possible meaning.

When the program loads transactions.json, it does not try to repair
it. If the JSON is broken or a record is invalid, it stops with a
message and leaves the file as it is, so no data is lost.

## Architectural choice: one file per job

I split the program into four files:

- budget_manager.py handles the terminal commands
- services.py calculates income, expenses and balance
- storage.py loads, saves and backs up the JSON file
- validation.py checks a single transaction

validation.py is used both when adding a transaction and when
loading the file, so the same rules apply everywhere. Splitting the
files also means I can test the calculations and the storage without
running the whole program or changing the real transactions. Having
several files takes a little more organization, but each part is
easier to find and update.

# Practice 2

## Cleaning decision: report problems, do not fix them

The program reads every row and checks it, but it never changes or
deletes anything in the original file. Each problem is written as a
message, and invalid rows are shown with their line number.

I decided not to correct values automatically. For example "Food",
"eur" or "26/11/2026" are reported as invalid instead of being fixed.
Some dates like 05/06/2026 could mean 5 June or 6 May, so guessing
could give wrong results.

For duplicate IDs, I exclude every copy, not only the second one.
In the invalid sample, the two DUP001 rows have different categories
and amounts, so the program cannot know which one is correct.

## Architectural choice: small functions in analysis.py

analysis.py is made of small functions that each do one job:
check_ids, check_dates and the other checks, overview,
monthly_summary, category_percentages, filter_transactions and
export_reports. Each one takes a DataFrame and returns a new one,
and none of them print anything. Only main() reads the terminal
commands and prints the results.

This makes the tests simple, because test_analysis.py can call each
function directly with the sample files, without running the
terminal commands. I kept analysis.py separate from budget_manager.py
so the Practice 1 commands still work exactly as before. The
--from-json option connects the two by turning transactions.json
into a CSV file.