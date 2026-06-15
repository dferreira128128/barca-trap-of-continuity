# Standalone reproduction of the two Monday Audit KPIs and the Top-6 stress test
# Run next to: barca_ultra_CORRECTED.csv, barca_combos_CORRECTED.csv, barca_opponent_tier_summary.csv
import pandas as pd

# KPI 1 - Control-Threat Gap
u = pd.read_csv("barca_ultra_CORRECTED.csv").sort_values("Season")
z = lambda c: (u[c]-u[c].mean())/u[c].std()
u["Control"] = (z("Pass %")+z("Avg Passes")+z("Under Pressure Pass %"))/3
u["Threat"]  = (z("Avg xG")+z("xG/Shot")+z("Key Passes/Game")+z("Final Third Pass/Game"))/4
u["Gap"]     = u["Control"]-u["Threat"]
print(u[["Season","Control","Threat","Gap"]].round(2).to_string(index=False))

# KPI 2 - Threat Concentration Index
c = pd.read_csv("barca_combos_CORRECTED.csv")
rows=[]
for s in sorted(c["Season"].unique()):
    by = c[c["Season"]==s].groupby("Passer")["IntoBox"].sum().sort_values(ascending=False)
    rows.append({"Season":s,"Top1":by.index[0],"Top1Share":round(by.iloc[0]/by.sum()*100,1),
                 "No2":by.index[1],"No2Vol":int(by.iloc[1]),
                 "Top3Share":round(by.head(3).sum()/by.sum()*100,1)})
print(pd.DataFrame(rows).to_string(index=False))

# Top-6 vs Rest stress test
t = pd.read_csv("barca_opponent_tier_summary.csv").set_index("Opponent_Tier")
for m in ["Barca_xG","Opponent_xG","Barca_Box_Entries","Opponent_Box_Entries","Barca_Pass_Pct"]:
    d = (t.loc["Top6",m]-t.loc["Rest",m])/t.loc["Rest",m]*100
    print(f"{m}: Rest {t.loc['Rest',m]:.2f} -> Top6 {t.loc['Top6',m]:.2f}  ({d:+.1f}%)")
