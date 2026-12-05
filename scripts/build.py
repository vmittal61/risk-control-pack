"""Creates sample data, expected results and the Excel pack. Run from repo root: python scripts/build.py
Prices are SYNTHETIC (random, fixed seed), not real market data."""
import random, datetime as dt
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import FormulaRule

random.seed(7)
STOCKS = [("RELIANCE","Energy",1300,300),("ONGC","Energy",250,600),("HDFCBANK","Financials",950,500),
 ("ICICIBANK","Financials",1350,250),("SBIN","Financials",800,300),("TCS","IT",3100,60),("INFY","IT",1500,120),
 ("ITC","Consumer",410,500),("HINDUNILVR","Consumer",2400,60),("SUNPHARMA","Pharma",1700,100),
 ("TATASTEEL","Metals",170,900),("HINDALCO","Metals",750,200)]
days, d = [], dt.date(2026,12,4)
while len(days) < 101:
    if d.weekday() < 5: days.append(d)
    d -= dt.timedelta(1)
days.reverse()
rows = []
for t,s,p,q in STOCKS:
    for day in days:
        p = round(p*(1+random.gauss(0,0.013)),2); rows.append((day,t,p))
prices = pd.DataFrame(rows, columns=["Date","Ticker","Close"])
prices.to_csv("data/input/price_history.csv", index=False)

last = prices[prices.Date==days[-1]].set_index("Ticker").Close
risk = pd.DataFrame([(days[-1],t,s,q,last[t]) for t,s,p,q in STOCKS], columns=["Date","Ticker","Sector","Quantity","Price"])
risk.to_csv("data/input/risk_system.csv", index=False)
led = risk.copy()
led.loc[led.Ticker=="INFY","Price"] = round(last["INFY"]*1.03,2)   # wrong price
led.loc[led.Ticker=="SBIN","Quantity"] -= 50                        # wrong quantity
led = led[led.Ticker!="SUNPHARMA"]                                  # missing record
led = pd.concat([led, led[led.Ticker=="ITC"]])                      # duplicate
led.loc[led.Ticker=="TCS","Ticker"] = "tcs "                        # dirty text
led.to_csv("data/input/finance_ledger.csv", index=False)

# ---- expected results (answer key for Alteryx) ----
c = led.assign(Ticker=led.Ticker.str.strip().str.upper())
dups = int(c.duplicated(["Date","Ticker"]).sum()); c = c.drop_duplicates(["Date","Ticker"])
m = risk.merge(c[["Ticker","Quantity","Price"]], on="Ticker", how="left", suffixes=("_Risk","_Fin"))
m["Value_Risk"] = m.Quantity_Risk*m.Price_Risk
m["Value_Fin"] = (m.Quantity_Fin*m.Price_Fin).fillna(0)
m["Difference"] = m.Value_Risk-m.Value_Fin
def status(r):
    if pd.isna(r.Quantity_Fin): return "Missing in Finance"
    if r.Quantity_Risk!=r.Quantity_Fin: return "Quantity break"
    if abs(r.Price_Risk/r.Price_Fin-1)>0.005: return "Price break"
    return "Matched"
m["Status"] = m.apply(status, axis=1)
m.round(2).to_csv("data/expected/reconciliation.csv", index=False)

total = m.Value_Risk.sum()
wide = prices.pivot(index="Date", columns="Ticker", values="Close")
qty = risk.set_index("Ticker").Quantity
# historical simulation: today's holdings applied to each past day's returns
pnl = (wide.pct_change().dropna()[qty.index] * (wide.iloc[-1][qty.index]*qty)).sum(axis=1)
pnl.round(2).rename("PnL").to_csv("data/input/daily_pnl.csv")
var95 = -pnl.sort_values().iloc[4]   # 5th worst of 100 days

def rag(v, lim): return "Red" if v>lim else "Amber" if v>0.8*lim else "Green"
lim = [("Single stock", r.Ticker, r.Value_Risk/total, 0.12) for r in m.itertuples()]
lim += [("Sector", s, v/total, 0.25) for s,v in m.groupby("Sector").Value_Risk.sum().items()]
lim += [("VaR 95% 1-day", "Portfolio", var95/total, 0.006)]
limits = pd.DataFrame(lim, columns=["Limit_Type","Name","Actual","Limit"])
limits["RAG"] = [rag(a,l) for a,l in zip(limits.Actual, limits.Limit)]
limits.round(4).to_csv("data/expected/limits.csv", index=False)

# ---- Excel pack ----
wb = Workbook(); H = PatternFill("solid", fgColor="1F3864")
def sheet(name, header, data, widths=18):
    ws = wb.create_sheet(name); ws.append(header)
    for r in data: ws.append(list(r))
    for cell in ws[1]: cell.font = Font(bold=True,color="FFFFFF"); cell.fill = H
    for i in range(len(header)): ws.column_dimensions[chr(65+i)].width = widths
    ws.freeze_panes = "A2"; return ws
wb.remove(wb.active)
n, ln = len(risk), len(led)
s = wb.create_sheet("Summary")
sheet("Risk_Data", list(risk.columns), risk.itertuples(index=False))
lw = sheet("Ledger_Data", list(led.columns)+["Clean_Ticker"], led.itertuples(index=False))
for i in range(2, ln+2): lw[f"F{i}"] = f"=UPPER(TRIM(B{i}))"
for name in ("Risk_Data","Ledger_Data"):
    for (cell,) in wb[name].iter_rows(min_row=2,max_col=1): cell.number_format="yyyy-mm-dd"
L = lambda col: f"Ledger_Data!${col}$2:${col}$500"
rec=[]
for i in range(2,n+2):
    f = f"MATCH(A{i},{L('F')},0)"
    rec.append((f"=Risk_Data!B{i}", f"=Risk_Data!D{i}", f'=IFERROR(INDEX({L("D")},{f}),"")', f"=Risk_Data!E{i}",
      f'=IFERROR(INDEX({L("E")},{f}),"")', f"=B{i}*D{i}", f'=IF(C{i}="",0,C{i}*E{i})', f"=F{i}-G{i}",
      f'=IF(C{i}="","Missing in Finance",IF(B{i}<>C{i},"Quantity break",IF(ABS(D{i}/E{i}-1)>0.005,"Price break","Matched")))',
      f"=Risk_Data!C{i}"))
rw = sheet("Reconciliation", ["Ticker","Qty_Risk","Qty_Finance","Price_Risk","Price_Finance","Value_Risk","Value_Finance","Difference","Status","Sector"], rec)
for row in rw.iter_rows(min_row=2,min_col=4,max_col=8):
    for cell in row: cell.number_format="#,##0.00"
ex = sheet("Exceptions", ["Ticker","Status","Difference","Driver / root cause","Owner","Action","Closed? (Y/N)"], [], 24)
for k in range(1,n+1):
    r=k+1
    for col,src in (("A","A"),("B","I"),("C","H")):
        ex[f"{col}{r}"] = f'=IFERROR(INDEX(Reconciliation!{src}:{src},MATCH({k},Reconciliation!$K:$K,0)),"")'
    ex[f"C{r}"].number_format="#,##0.00"
rw["K1"]="Exception_No"
for i in range(2,n+2): rw[f"K{i}"]=f'=IF(I{i}="Matched","",COUNTIF($I$2:I{i},"<>Matched"))'
va=[]
for i in range(2,n+2):
    R=lambda c:f"Reconciliation!{c}{i}"
    va.append((f"={R('A')}", f'=IF({R("C")}="",0,({R("B")}-{R("C")})*{R("D")})', f'=IF({R("C")}="",0,({R("D")}-{R("E")})*{R("C")})',
        f'=IF({R("C")}="",{R("F")},0)', f"=B{i}+C{i}+D{i}", f'=IF(ABS(E{i}-{R("H")})<0.01,"OK","CHECK")'))
vw=sheet("Variance_Analysis",["Ticker","Quantity_Effect","Price_Effect","Missing_Effect","Total_Explained","Ties_Out"],va)
for row in vw.iter_rows(min_row=2,min_col=2,max_col=5):
    for cell in row: cell.number_format="#,##0.00"
lr=[]
for k,x in enumerate(limits.itertuples(),2):
    rng=f"Reconciliation!$F$2:$F${n+1}"
    if x.Limit_Type=="Single stock": a=f'=SUMIF(Reconciliation!$A$2:$A${n+1},B{k},{rng})/SUM({rng})'
    elif x.Limit_Type=="Sector": a=f'=SUMIF(Reconciliation!$J$2:$J${n+1},B{k},{rng})/SUM({rng})'
    else: a=f'=VaR!B2/SUM({rng})'
    lr.append((x.Limit_Type,x.Name,a,x.Limit,f'=IF(C{k}>D{k},"Red",IF(C{k}>0.8*D{k},"Amber","Green"))'))
lw2 = sheet("Limits", ["Limit_Type","Name","Actual","Limit","RAG"], lr)
for row in lw2.iter_rows(min_row=2,min_col=3,max_col=4):
    for cell in row: cell.number_format="0.00%"
v = sheet("VaR", ["Measure","Value"], [("1-day VaR 95% (INR)", f"=-SMALL(D2:D{len(pnl)+1},5)")], 24)
v["D1"]="Daily_PnL"; v.column_dimensions["D"].width=16
for i,val in enumerate(pnl,2): v[f"D{i}"]=round(float(val),2)
v["B2"].number_format="#,##0"
sheet("QA_Checklist", ["Check","Result (Pass/Fail)","Checked by","Comment"], [(x,"","","") for x in [
 "Both input files carry today's date","Row counts noted for both files","Duplicates identified and logged",
 "Every break has a driver and an owner","Red limits escalated per matrix","Commentary matches the numbers","Totals agree to Alteryx output"]], 40)
s.column_dimensions["A"].width=34; s.column_dimensions["B"].width=22
s["A1"]="Daily Risk & Reconciliation Summary"; s["A1"].font=Font(bold=True,size=14)
s["A2"]="Sample data: prices are synthetic"
items=[("Portfolio value, Risk (INR)",f"=SUM(Reconciliation!F2:F{n+1})","#,##0"),
 ("Portfolio value, Finance (INR)",f"=SUM(Reconciliation!G2:G{n+1})","#,##0"),
 ("Net difference (INR)","=B3-B4","#,##0"),
 ("Reconciliation breaks",f'=COUNTIF(Reconciliation!I2:I{n+1},"<>Matched")',"0"),
 ("Duplicate ledger rows",f'=COUNTA({L("F")})-SUMPRODUCT(({L("F")}<>"")/COUNTIF({L("F")},{L("F")}&""))',"0"),
 ("1-day VaR 95% (INR)","=VaR!B2","#,##0"),
 ("Red limits",f'=COUNTIF(Limits!E2:E{len(lr)+1},"Red")',"0"),
 ("Amber limits",f'=COUNTIF(Limits!E2:E{len(lr)+1},"Amber")',"0")]
for i,(a,f,fmt) in enumerate(items,3): s[f"A{i}"]=a; s[f"B{i}"]=f; s[f"B{i}"].number_format=fmt
s["A12"]="Commentary (write each day)"; s["A12"].font=Font(bold=True)
s.merge_cells("A13:F18"); s["A13"].alignment=Alignment(wrap_text=True,vertical="top")
for ws,rng in ((lw2,f"E2:E{len(lr)+1}"),):
    for word,col in (("Red","F4B6B6"),("Amber","FFE699"),("Green","C6EFCE")):
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f'E2="{word}"'], fill=PatternFill("solid",bgColor=col)))
for r in range(2,n+2):
    pick=lambda a,b,c: f'=IF(B{r}="Quantity break","{a}",IF(B{r}="Price break","{b}",IF(B{r}="Missing in Finance","{c}","")))'
    ex[f"D{r}"]=pick("Quantity differs between Risk and Finance; check trade booking","Price differs by more than 0.5%; check price source","Record in Risk but not in Finance ledger")
    ex[f"E{r}"]=pick("Finance operations","Market data team","Finance operations")
    ex[f"F{r}"]=pick("Confirm trade quantity and correct source","Verify closing price and correct source","Post the missing record and rerun")
    ex[f"G{r}"]=f'=IF(B{r}="","","N")'
    for c in "DEF": ex[f"{c}{r}"].alignment=Alignment(wrap_text=True,vertical="top")
ex.column_dimensions["D"].width=55; ex.column_dimensions["F"].width=42
s["A13"]='="Risk and Finance differ by INR "&TEXT(B5,"#,##0")&" across "&B6&" breaks, with "&B7&" duplicate ledger row(s). "&B9&" limit(s) are Red and "&B10&" Amber. Red limits go to the risk manager; breaks stay open until the source is corrected."'
qa=wb["QA_Checklist"]
qa["E1"]="How to check"; qa["E1"].font=Font(bold=True,color="FFFFFF"); qa["E1"].fill=H; qa.column_dimensions["E"].width=60
for i,t in enumerate(["Date column in Risk_Data and Ledger_Data","Count rows in both data tabs","Summary: duplicate ledger rows; log in docs/issue_log.md","Exceptions: columns D and E","Limits tab against docs/escalation_matrix.md","Summary commentary against figures above it","Compare with data/output/reconciliation.csv"],2): qa[f"E{i}"]=t
wb.save("excel/Daily_Risk_Pack.xlsx")
print("total",round(total),"var",round(var95),"dups",dups)
print(m[m.Status!="Matched"][["Ticker","Status","Difference"]].to_string(index=False))
print(limits[limits.RAG!="Green"].to_string(index=False))
