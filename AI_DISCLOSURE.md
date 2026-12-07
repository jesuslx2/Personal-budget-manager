# How I used AI

I used ChatGPT to help me organize my ideas and work through
Practice 2 step by step. It helped me write and correct code,
implement pandas for checking and analysing transactions,
and connect the new features to my Practice 1 budget manager.
It also helped me with analysis.py, test_analysis.py, and project documentation.

ChatGPT also suggested code, tests, and documentation.
I entered and updated the code in PyCharm, ran the program
and tests myself, and shared the results to check each stage.

## The 2 Examples checked

1. Month validation
Input: --month 2026-1.
Expected: reject the month because it must use YYYY-MM.
Actual: the program displayed the expected format error.
Correction: added a strict format check.

2. Percentages before rounding
Input: one valid expense of 0.004 EUR.
Expected: its category represents 100% of expenses.
Actual: the automated test passed with 100.0%.
Correction: moved rounding until after percentage calculations.
