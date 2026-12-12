# Daily Risk Reporting & Reconciliation Control Pack
A portfolio project: reconcile a risk feed against a finance ledger, flag limit breaches, report and document.

**Data is chosen on a working trading day.** NSE tickers are used as labels; prices, holdings and limits are made up.

**Status:** Excel pack recalculated in LibreOffice. Alteryx workflow and Tableau workbook are script-generated and not yet tested in those tools.

| Folder | Contents |
|---|---|
| `data/` | Inputs and expected results |
| `scripts/build.py` | Regenerates data and Excel (needs pandas, openpyxl) |
| `alteryx/` | Workflow and build guide |
| `excel/` | Daily pack and refresh macro |
| `tableau/` | Dashboard workbook and build guide |
| `docs/` | SOP, escalation matrix, issue log, UAT log |

## Terms
- **Exposure:** quantity x price
- **Concentration:** share of the portfolio in one stock or sector
- **VaR (95%, 1-day):** loss exceeded on about 1 day in 20, from the last 100 days applied to today's holdings
- **Reconciliation:** checking two sources agree
- **Limit:** maximum allowed; Amber above 80% of it, Red above it

## Results preview
Workflow and dashboard made using live trading stocks data. 


## Screenshots

### Alteryx workflow
![Alteryx workflow](alteryx/Screenshot%202026-12-12%20093550.png)

### Tableau dashboard
![Tableau dashboard](tableau/Screenshot%202026-12-12%20100537.png)
