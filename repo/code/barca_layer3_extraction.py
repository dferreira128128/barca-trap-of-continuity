# ════════════════════════════════════════════════════════════════════════
#  BARCA LAYER 3 EXTRACTION  ·  Minutes/Per-90 + Pass-Combination Network
#  Pulls BOTH in one pass (same event loop) so you only scrape once.
#  Output A: barca_per90.csv      — true per-90 player metrics via minutes
#  Output B: barca_combos.csv     — pass combinations (passer -> receiver) per season
#  Runtime: ~20-30 min. Caches to Drive; re-run just reloads.
# ════════════════════════════════════════════════════════════════════════

from statsbombpy import sb
import pandas as pd, numpy as np, os
from collections import defaultdict

CACHE_90  = '/content/drive/MyDrive/barca_per90.csv'
CACHE_CMB = '/content/drive/MyDrive/barca_combos.csv'

seasons_to_check = [
    (38,'2005/06'),(39,'2006/07'),(40,'2007/08'),(41,'2008/09'),
    (21,'2009/10'),(22,'2010/11'),(23,'2011/12'),(24,'2012/13'),
    (25,'2013/14'),(26,'2014/15'),(27,'2015/16'),(1,'2016/17'),
    (2,'2017/18'),(4,'2018/19')
]
managers = {'2005/06':'Rijkaard','2006/07':'Rijkaard','2007/08':'Rijkaard',
 '2008/09':'Guardiola','2009/10':'Guardiola','2010/11':'Guardiola','2011/12':'Guardiola',
 '2012/13':'Vilanova','2013/14':'Martino','2014/15':'Luis Enrique','2015/16':'Luis Enrique',
 '2016/17':'Luis Enrique','2017/18':'Valverde','2018/19':'Valverde'}

if os.path.exists(CACHE_90) and os.path.exists(CACHE_CMB):
    print("Both caches exist. Delete them on Drive to force re-scrape.")
else:
    # ---- minutes accumulator: (season, player) -> minutes, plus event counts ----
    def new_p():
        return {'minutes':0.0,'matches':0,'goals':0,'xg':0.0,'assists':0,
                'shots':0,'key_passes':0,'passes':0,'passes_cmp':0,
                'prog_passes':0,'final_third_passes':0,'dribbles':0,'dribbles_cmp':0,
                'carries':0,'prog_carries':0,'pressures':0,'high_press':0,
                'interceptions':0,'ball_recov':0,'duels':0,'duels_won':0,
                'box_touches':0,'xa':0.0}
    pacc = defaultdict(new_p)
    # ---- combo accumulator: (season, passer, receiver) -> count, and into-box count ----
    combo = defaultdict(lambda: {'passes':0,'into_box':0,'final_third':0})

    def minutes_from_lineup(events, match_id, barca_team):
        """Derive each player's minutes from Starting XI + Substitution events + match end."""
        # match end time
        try:
            end = events['minute'].max()
        except Exception:
            end = 90
        mins = {}
        # starting XI
        sx = events[(events['type']=='Starting XI') & (events['team']==barca_team)]
        starters = set()
        for _,r in sx.iterrows():
            tac = r.get('tactics')
            if isinstance(tac, dict):
                for pos in tac.get('lineup', []):
                    nm = pos.get('player',{}).get('name')
                    if nm: starters.add(nm); mins[nm] = end  # default full match
        # subs: player_off gets minute, player_on gets end-minute
        subs = events[(events['type']=='Substitution') & (events['team']==barca_team)]
        for _,r in subs.iterrows():
            m = r.get('minute', end)
            off = r.get('player')
            on  = r.get('substitution_replacement')
            if isinstance(on, dict): on = on.get('name')
            if off in mins: mins[off] = m
            if on: mins[on] = end - m
        return mins, end

    for season_id, season_name in seasons_to_check:
        print(f"{season_name} ...", end=' ', flush=True)
        matches = sb.matches(competition_id=11, season_id=season_id)
        bm = matches[matches['home_team'].str.contains('Barcelona',na=False) |
                     matches['away_team'].str.contains('Barcelona',na=False)]
        for _,match in bm.iterrows():
            try:
                ev = sb.events(match_id=match['match_id'])
                bt = [t for t in ev['team'].unique() if 'Barcelona' in str(t)]
                if not bt: continue
                bt = bt[0]
                mins, end = minutes_from_lineup(ev, match['match_id'], bt)
                bev = ev[ev['team']==bt].copy()

                # accumulate minutes
                for nm,mn in mins.items():
                    key=(season_name,nm); pacc[key]['minutes']+=max(0,min(mn,end)); pacc[key]['matches']+=1

                # per-player events
                for player,pev in bev.groupby('player'):
                    if not isinstance(player,str): continue
                    a=pacc[(season_name,player)]
                    passes=pev[pev['type']=='Pass']
                    a['passes']+=len(passes); a['passes_cmp']+=passes['pass_outcome'].isna().sum()
                    if len(passes):
                        sx_=passes['location'].apply(lambda l:l[0] if isinstance(l,list) else np.nan)
                        ex_=passes['pass_end_location'].apply(lambda l:l[0] if isinstance(l,list) else np.nan)
                        a['prog_passes']+=((ex_-sx_)>10).sum()
                        a['final_third_passes']+=(ex_>=80).sum()
                        if 'pass_shot_assist' in passes: a['key_passes']+=passes['pass_shot_assist'].fillna(False).sum()
                        if 'pass_goal_assist' in passes: a['assists']+=passes['pass_goal_assist'].fillna(False).sum()
                    shots=pev[pev['type']=='Shot']
                    a['shots']+=len(shots); a['goals']+=(shots['shot_outcome']=='Goal').sum()
                    a['xg']+=shots['shot_statsbomb_xg'].fillna(0).sum()
                    dr=pev[pev['type']=='Dribble']; a['dribbles']+=len(dr); a['dribbles_cmp']+=(dr['dribble_outcome']=='Complete').sum()
                    ca=pev[pev['type']=='Carry']
                    a['carries']+=len(ca)
                    if len(ca):
                        cx=ca['location'].apply(lambda l:l[0] if isinstance(l,list) else np.nan)
                        cex=ca['carry_end_location'].apply(lambda l:l[0] if isinstance(l,list) else np.nan)
                        a['prog_carries']+=((cex-cx)>10).sum()
                    pr=pev[pev['type']=='Pressure']; a['pressures']+=len(pr)
                    if len(pr):
                        px=pr['location'].apply(lambda l:l[0] if isinstance(l,list) else np.nan); a['high_press']+=(px>=70).sum()
                    a['interceptions']+=(pev['type']=='Interception').sum()
                    a['ball_recov']+=(pev['type']=='Ball Recovery').sum()
                    du=pev[pev['type']=='Duel']; a['duels']+=len(du)
                    a['duels_won']+=du['duel_outcome'].isin(['Won','Success','Success In Play','Success Out']).sum() if len(du) else 0

                # pass combinations (completed passes with a recipient)
                cp = bev[(bev['type']=='Pass') & (bev['pass_outcome'].isna())].copy()
                if 'pass_recipient' in cp.columns:
                    for _,r in cp.iterrows():
                        passer=r.get('player'); rec=r.get('pass_recipient')
                        if not isinstance(passer,str) or not isinstance(rec,str): continue
                        endloc=r.get('pass_end_location')
                        ex_=endloc[0] if isinstance(endloc,list) else np.nan
                        ey_=endloc[1] if isinstance(endloc,list) else np.nan
                        c=combo[(season_name,passer,rec)]; c['passes']+=1
                        if ex_>=102 and 18<=ey_<=62: c['into_box']+=1
                        if ex_>=80: c['final_third']+=1
            except Exception:
                continue
        print("done")

    # ---- build per-90 frame ----
    rows=[]
    for (season,player),a in pacc.items():
        m=a['minutes']
        if m<200: continue   # filter cameo-only player-seasons
        n90=m/90.0
        rows.append({'Season':season,'Manager':managers[season],'Player':player,
            'Minutes':round(m),'Matches':a['matches'],'Nineties':round(n90,1),
            'Goals':int(a['goals']),'Goals/90':round(a['goals']/n90,2),
            'xG/90':round(a['xg']/n90,2),'Shots/90':round(a['shots']/n90,2),
            'Assists':int(a['assists']),'Assists/90':round(a['assists']/n90,2),
            'KeyPasses/90':round(a['key_passes']/n90,2),
            'Passes/90':round(a['passes']/n90,1),
            'Pass%':round(a['passes_cmp']/a['passes']*100,1) if a['passes'] else 0,
            'ProgPasses/90':round(a['prog_passes']/n90,1),
            'FinalThirdPasses/90':round(a['final_third_passes']/n90,1),
            'Dribbles/90':round(a['dribbles']/n90,1),
            'Dribble%':round(a['dribbles_cmp']/a['dribbles']*100,1) if a['dribbles'] else 0,
            'Carries/90':round(a['carries']/n90,1),
            'ProgCarries/90':round(a['prog_carries']/n90,1),
            'Pressures/90':round(a['pressures']/n90,1),
            'Interceptions/90':round(a['interceptions']/n90,1),
            'BallRecoveries/90':round(a['ball_recov']/n90,1),
            'Duel%':round(a['duels_won']/a['duels']*100,1) if a['duels'] else 0})
    df90=pd.DataFrame(rows).sort_values(['Season','Minutes'],ascending=[True,False])
    df90.to_csv(CACHE_90,index=False)
    print(f"✓ per-90: {len(df90)} player-seasons -> {CACHE_90}")

    # ---- build combos frame (top links only, to keep it manageable) ----
    crows=[]
    for (season,passer,rec),c in combo.items():
        if c['passes']>=20:   # meaningful links only
            crows.append({'Season':season,'Passer':passer,'Receiver':rec,
                'Passes':c['passes'],'IntoBox':c['into_box'],'FinalThird':c['final_third']})
    dfc=pd.DataFrame(crows).sort_values(['Season','Passes'],ascending=[True,False])
    dfc.to_csv(CACHE_CMB,index=False)
    print(f"✓ combos: {len(dfc)} links -> {CACHE_CMB}")

from google.colab import files
files.download(CACHE_90)
files.download(CACHE_CMB)
print("\nDownloads triggered — upload both CSVs back to the chat.")
