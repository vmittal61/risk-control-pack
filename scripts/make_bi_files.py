"""Writes the Alteryx workflow (.yxmd) and Tableau workbook (.twb). Run from repo root."""
from xml.sax.saxutils import quoteattr as q, escape
nodes, links = [], []
B="AlteryxBasePluginsGui"
def node(plugin, cfg, entry, x, y, attrs="", dll="AlteryxBasePluginsEngine.dll", gui=B):
    i=len(nodes)+1
    nodes.append(f'<Node ToolID="{i}"><GuiSettings Plugin="{gui}.{plugin}.{plugin}"><Position x="{x}" y="{y}"/></GuiSettings><Properties><Configuration{attrs}>{cfg}</Configuration></Properties><EngineSettings EngineDll="{dll}" EngineDllEntryPoint="{entry}"/></Node>')
    return i
def link(a,b,out="Output",inp="Input",name=""):
    n=f' name="{name}"' if name else ""
    links.append(f'<Connection{n}><Origin ToolID="{a}" Connection="{out}"/><Destination ToolID="{b}" Connection="{inp}"/></Connection>')
def inp(f,x,y): return node("DbFileInput",f'<File RecordLimit="" SearchSubDirs="False" FileFormat="0">..\\data\\input\\{f}</File><FormatSpecificOptions><HeaderRow>True</HeaderRow><Delimeter>,</Delimeter></FormatSpecificOptions>',"AlteryxDbFileInput",x,y)
def out(f,x,y): return node("DbFileOutput",f'<File MaxRecords="" FileFormat="0">..\\data\\output\\{f}</File><FormatSpecificOptions><LineEndStyle>CRLF</LineEndStyle><Delimeter>,</Delimeter><HeaderRow>True</HeaderRow></FormatSpecificOptions><MultiFile value="False"/>',"AlteryxDbFileOutput",x,y)
def formula(fields,x,y):
    body="".join(f'<FormulaField expression={q(e)} field="{n}" size="{100 if t=="V_WString" else 8}" type="{t}"/>' for n,t,e in fields)
    return node("Formula",f"<FormulaFields>{body}</FormulaFields>","AlteryxFormula",x,y)
def summ(fields,x,y):
    body="".join(f'<SummarizeField field="{f}" action="{a}" rename="{r}"/>' for f,a,r in fields)
    return node("Summarize",f"<SummarizeFields>{body}</SummarizeFields>","AlteryxSummarize",x,y,dll="AlteryxSpatialPluginsEngine.dll",gui="AlteryxSpatialPluginsGui")
def union(x,y): return node("Union","<ByName_ErrorMode>Warning</ByName_ErrorMode><ByName_OutputMode>All</ByName_OutputMode><Mode>ByName</Mode>","AlteryxUnion",x,y)
def append(target,source,x,y):
    i=node("AppendFields",'<CartesianMode>Allow</CartesianMode>',"AlteryxAppendFields",x,y)
    link(target,i,inp="Targets"); link(source,i,inp="Source"); return i

D,S="Double","V_WString"
risk=inp("risk_system.csv",50,100); led=inp("finance_ledger.csv",50,250)
rf=formula([("Quantity",S,"Trim([Quantity])"),("Value_Risk",D,"ToNumber([Quantity])*ToNumber([Price])")],160,100); link(risk,rf)
lf=formula([("Ticker",S,"Uppercase(Trim([Ticker]))")],160,250); link(led,lf)
un=node("Unique",'<UniqueFields><Field field="Date"/><Field field="Ticker"/></UniqueFields>',"AlteryxUnique",270,250); link(lf,un)
join=node("Join",'<JoinInfo connection="Left"><Field field="Date"/><Field field="Ticker"/></JoinInfo><JoinInfo connection="Right"><Field field="Date"/><Field field="Ticker"/></JoinInfo>',"AlteryxJoin",380,170,' joinByRecordPos="False"')
link(rf,join,inp="Left"); link(un,join,out="Unique",inp="Right")
u=union(490,170); link(join,u,out="Join",name="#1"); link(join,u,out="Left",name="#2")
calc=formula([
 ("Value_Fin",D,"IF IsNull([Right_Quantity]) THEN 0 ELSE ToNumber([Right_Quantity])*ToNumber([Right_Price]) ENDIF"),
 ("Difference",D,"[Value_Risk]-[Value_Fin]"),
 ("Status",S,'IF IsNull([Right_Quantity]) THEN "Missing in Finance" ELSEIF ToNumber([Quantity])!=ToNumber([Right_Quantity]) THEN "Quantity break" ELSEIF Abs(ToNumber([Price])/ToNumber([Right_Price])-1)>0.005 THEN "Price break" ELSE "Matched" ENDIF')],600,170); link(u,calc)
link(calc,out("reconciliation.csv",720,100))
total=summ([("Value_Risk","Sum","Total")],720,250); link(calc,total)
RAG=("RAG",S,'IF [Actual]>[Limit] THEN "Red" ELSEIF [Actual]>0.8*[Limit] THEN "Amber" ELSE "Green" ENDIF')
def limit(src,kind,name,value,lim,y):
    a=append(src,total,840,y)
    f=formula([("Limit_Type",S,f'"{kind}"'),("Name",S,name),("Actual",D,f"{value}/[Total]"),("Limit",D,str(lim))],950,y); link(a,f)
    s=summ([(c,"GroupBy",c) for c in ("Limit_Type","Name","Actual","Limit")],1060,y); link(f,s); return s
stock=limit(calc,"Single stock","[Ticker]","[Value_Risk]",0.12,300)
sec=summ([("Sector","GroupBy","Sector"),("Value_Risk","Sum","V")],720,400); link(calc,sec)
sector=limit(sec,"Sector","[Sector]","[V]",0.25,400)
pnl=inp("daily_pnl.csv",50,520)
pf=formula([("P",D,"ToNumber([PnL])")],160,520); link(pnl,pf)
so=node("Sort",'<SortInfo locale="0"><Field field="P" order="Ascending"/></SortInfo>',"AlteryxSort",270,520); link(pf,so)
sa=node("Sample",'<Mode>First</Mode><N>5</N><GroupFields orderChanged="False"/>',"AlteryxSample",380,520); link(so,sa)
mx=summ([("P","Max","P5")],490,520); link(sa,mx)
var=limit(mx,"VaR 95% 1-day",'"Portfolio"',"-[P5]",0.006,520)
all_=union(1170,400)
for k,s in enumerate((stock,sector,var),1): link(s,all_,name=f"#{k}")
rag=formula([RAG],1280,400); link(all_,rag); link(rag,out("limits.csv",1390,400))
open("alteryx/risk_control.yxmd","w").write(f'<?xml version="1.0"?>\n<AlteryxDocument yxmdVer="2022.1"><Nodes>{"".join(nodes)}</Nodes><Connections>{"".join(links)}</Connections><Properties><MetaInfo><Name>risk_control</Name></MetaInfo></Properties></AlteryxDocument>\n')

# ---- Tableau ----
def ds(name,fn,cols):
    rel="".join(f"<column datatype='{t}' name='{c}' ordinal='{i}'/>" for i,(c,t) in enumerate(cols))
    return f"""<datasource caption='{name}' inline='true' name='{name}' version='18.1'><connection class='federated'><named-connections><named-connection caption='{fn}' name='tx_{name}'><connection class='textscan' directory='../data/expected' filename='{fn}.csv'/></named-connection></named-connections><relation connection='tx_{name}' name='{fn}.csv' table='[{fn}#csv]' type='table'><columns character-set='UTF-8' header='yes' locale='en_US' separator=','>{rel}</columns></relation></connection></datasource>"""
R=[("Date","date"),("Ticker","string"),("Sector","string"),("Quantity_Risk","integer"),("Price_Risk","real"),("Quantity_Fin","real"),("Price_Fin","real"),("Value_Risk","real"),("Value_Fin","real"),("Difference","real"),("Status","string")]
L=[("Limit_Type","string"),("Name","string"),("Actual","real"),("Limit","real"),("RAG","string")]
types=dict(R+L)
def ws(title,src,dim,measure,color=None):
    def inst(c,agg):
        return (f"[sum:{c}:qk]",f"<column-instance column='[{c}]' derivation='Sum' name='[sum:{c}:qk]' pivot='key' type='quantitative'/>") if agg else (f"[none:{c}:nk]",f"<column-instance column='[{c}]' derivation='None' name='[none:{c}:nk]' pivot='key' type='nominal'/>")
    used=[(dim,False),(measure,True)]+([(color,False)] if color else [])
    cols="".join(f"<column datatype='{types[c]}' name='[{c}]' role='{'measure' if a else 'dimension'}' type='{'quantitative' if a else 'nominal'}'/>" for c,a in used)
    insts="".join(inst(c,a)[1] for c,a in used)
    enc=f"<encodings><color column='[{src}].[none:{color}:nk]'/></encodings>" if color else ""
    return f"""<worksheet name='{title}'><table><view><datasources><datasource name='{src}'/></datasources><datasource-dependencies datasource='{src}'>{cols}{insts}</datasource-dependencies><aggregation value='true'/></view><style/><panes><pane><view><breakdown value='auto'/></view><mark class='Bar'/>{enc}</pane></panes><rows>[{src}].{inst(dim,False)[0]}</rows><cols>[{src}].{inst(measure,True)[0]}</cols></table></worksheet>"""
sheets=[("Reconciliation difference","recon","Ticker","Difference","Status"),("Sector exposure","recon","Sector","Value_Risk",None),("Limit usage","limits","Name","Actual","RAG")]
zones="".join(f"<zone h='33000' id='{i+3}' name='{s[0]}' w='100000' x='0' y='{i*33000}'/>" for i,s in enumerate(sheets))
twb=f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook version='18.1'><datasources>{ds('recon','reconciliation',R)}{ds('limits','limits',L)}</datasources><worksheets>{"".join(ws(*s) for s in sheets)}</worksheets><dashboards><dashboard name='Daily Risk Dashboard'><size maxheight='900' maxwidth='1200' minheight='900' minwidth='1200'/><zones><zone h='100000' id='2' type='layout-basic' w='100000' x='0' y='0'>{zones}</zone></zones></dashboard></dashboards></workbook>"""
open("tableau/risk_dashboard.twb","w").write(twb)
import xml.dom.minidom as m
m.parse("alteryx/risk_control.yxmd"); m.parse("tableau/risk_dashboard.twb"); print("XML ok")

# Indent both files so they are readable line by line
import xml.etree.ElementTree as ET
for path in ("alteryx/risk_control.yxmd","tableau/risk_dashboard.twb"):
    tree=ET.parse(path); ET.indent(tree,space="  "); tree.write(path,encoding="utf-8",xml_declaration=True)
