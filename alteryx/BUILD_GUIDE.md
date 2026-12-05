# Alteryx build guide
Save the workflow as `alteryx/risk_control.yxmd`. Check results against `data/expected/`.

## A. Reconciliation
1. **Input Data** x2: `risk_system.csv`, `finance_ledger.csv`.
2. **Select** on both: Quantity = Int32, Price = Double.
3. **Data Cleansing** on ledger: trim leading/trailing whitespace, modify case to UPPER (Ticker only).
4. **Unique** on ledger by Date + Ticker. The D output is your duplicate log (expect 1 row).
5. **Join** on Date + Ticker (Left = risk, Right = ledger). Rename right fields to Quantity_Fin, Price_Fin.
6. **Union** the J and L outputs (auto config by name). L = missing in Finance.
7. **Formula**:
   - Value_Risk: `[Quantity]*[Price]`
   - Value_Fin: `IIF(IsNull([Quantity_Fin]),0,[Quantity_Fin]*[Price_Fin])`
   - Difference: `[Value_Risk]-[Value_Fin]`
   - Status: `IF IsNull([Quantity_Fin]) THEN "Missing in Finance" ELSEIF [Quantity]!=[Quantity_Fin] THEN "Quantity break" ELSEIF Abs([Price]/[Price_Fin]-1)>0.005 THEN "Price break" ELSE "Matched" ENDIF`
8. **Output Data**: `data/output/reconciliation.csv`.

The R output (in Finance only) is empty with this sample. Add a Browse and check it every run.

## B. Limits
1. **Summarize** the step 7 data: Sum Value_Risk (portfolio total).
2. **Append Fields** the total to every row; **Formula** Actual = `[Value_Risk]/[Sum_Value_Risk]`; Limit = 0.12.
3. **Summarize** by Sector, append total, same calculation with Limit = 0.25.
4. **Input** `daily_pnl.csv`, set PnL to Double, **Sort** ascending, **Select Records** 5 (5th worst of 100 days). VaR = `-[PnL]`, divided by total, Limit = 0.006.
5. **Union** the three, then **Formula** RAG: `IF [Actual]>[Limit] THEN "Red" ELSEIF [Actual]>0.8*[Limit] THEN "Amber" ELSE "Green" ENDIF`
6. **Output Data**: `data/output/limits.csv`.
