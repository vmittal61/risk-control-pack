# Tableau dashboard guide
Connect to `data/output/reconciliation.csv` and `limits.csv` (or the copies in `data/expected/`) as two separate data sources.

1. **Breaks:** Status on Rows, count of Ticker on Columns.
2. **Difference by stock:** Ticker on Rows, SUM(Difference) on Columns, filter out Matched.
3. **Sector exposure:** Sector on Rows, SUM(Value_Risk) on Columns.
4. **Limits:** Limit Type and Name on Rows, Actual on Columns, RAG on Color (Red/Amber/Green), Limit on Detail as a reference line per cell.
5. Put all four on one dashboard titled "Daily Risk Control Dashboard (sample data)".

Save the workbook here and add a screenshot as `tableau/dashboard.png`.
