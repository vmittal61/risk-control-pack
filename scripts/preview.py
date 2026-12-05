"""Draws a preview of the results with matplotlib (NOT a Tableau screenshot). Run from repo root."""
import pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
r=pd.read_csv("data/expected/reconciliation.csv"); l=pd.read_csv("data/expected/limits.csv")
C={"Red":"#c0392b","Amber":"#e6a100","Green":"#2e8b57"}
fig=plt.figure(figsize=(14,10)); g=fig.add_gridspec(3,2,height_ratios=[0.35,1,1.2])
t=fig.add_subplot(g[0,:]); t.axis("off")
kpi=[("Portfolio value (INR)",f"{r.Value_Risk.sum():,.0f}"),("Breaks",str((r.Status!="Matched").sum())),("Red limits",str((l.RAG=="Red").sum())),("Amber limits",str((l.RAG=="Amber").sum()))]
for i,(a,b) in enumerate(kpi):
    t.text(i/4+.125,.6,b,ha="center",fontsize=24,weight="bold"); t.text(i/4+.125,.05,a,ha="center",color="#555")
a=fig.add_subplot(g[1,0]); x=r[r.Status!="Matched"]
bars=a.barh(x.Ticker+" ("+x.Status+")",x.Difference,color="#1f3864"); a.bar_label(bars,fmt="{:,.0f}",padding=3); a.axvline(0,color="k",lw=.8); a.margins(x=.2); a.set_title("Reconciliation difference, INR (Risk minus Finance)")
a=fig.add_subplot(g[1,1]); s=r.groupby("Sector").Value_Risk.sum().sort_values()/r.Value_Risk.sum()*100
bars=a.barh(s.index,s.values,color="#1f3864"); a.bar_label(bars,fmt="%.1f%%",padding=3); a.axvline(25,ls="--",color=C["Red"]); a.margins(x=.15); a.set_title("Sector concentration (dashed line: 25% limit)")
a=fig.add_subplot(g[2,:]); u=l.assign(use=l.Actual/l.Limit*100)
bars=a.bar(u.Name.where(u.Name!="Portfolio","VaR"),u.use,color=u.RAG.map(C)); a.bar_label(bars,fmt="%.0f%%",fontsize=8); a.axhline(100,ls="--",color=C["Red"]); a.axhline(80,ls=":",color=C["Amber"]); a.tick_params(axis="x",rotation=45); a.set_title("Limit used (above 100% is Red, above 80% is Amber)")
fig.suptitle("Daily Risk Control: results preview (Python, synthetic data)",fontsize=16,weight="bold")
fig.tight_layout(); fig.savefig("docs/results_preview.png",dpi=130)
