# ════════════════════════════════════════════════════════════════
#  BARCA PLAYER-LEVEL EXTRACTION  ·  StatsBomb Open Data (La Liga)
#  Keeps the PLAYER dimension. Run once, caches to Drive.
#  Runtime: ~15-25 min (it pulls events for all 449 matches).
# ════════════════════════════════════════════════════════════════

from statsbombpy import sb
import pandas as pd
import numpy as np
import os

# --- Cache: skip the whole scrape if we already did it ---
CACHE = '/content/drive/MyDrive/barca_players.csv'
if os.path.exists(CACHE):
    df_players = pd.read_csv(CACHE)
    print(f"Loaded cached player data: {len(df_players)} player-seasons. Delete {CACHE} to force re-scrape.")
else:
    seasons_to_check = [
        (38, '2005/06'), (39, '2006/07'), (40, '2007/08'), (41, '2008/09'),
        (21, '2009/10'), (22, '2010/11'), (23, '2011/12'), (24, '2012/13'),
        (25, '2013/14'), (26, '2014/15'), (27, '2015/16'), (1, '2016/17'),
        (2, '2017/18'), (4, '2018/19')
    ]
    managers = {
        '2005/06':'Rijkaard','2006/07':'Rijkaard','2007/08':'Rijkaard',
        '2008/09':'Guardiola','2009/10':'Guardiola','2010/11':'Guardiola',
        '2011/12':'Guardiola','2012/13':'Vilanova','2013/14':'Martino',
        '2014/15':'Luis Enrique','2015/16':'Luis Enrique','2016/17':'Luis Enrique',
        '2017/18':'Valverde','2018/19':'Valverde'
    }

    # nested dict: (season, player) -> accumulators
    from collections import defaultdict
    def new_acc():
        return {
            'apps': set(),            # match_ids the player appeared in
            'minutes_proxy': 0,       # events as a rough activity proxy
            'passes': 0, 'passes_cmp': 0,
            'prog_passes': 0, 'final_third_passes': 0,
            'key_passes': 0, 'assists': 0, 'through_balls': 0, 'crosses': 0,
            'shots': 0, 'goals': 0, 'xg': 0.0, 'shots_on_target': 0,
            'carries': 0, 'prog_carries': 0,
            'dribbles': 0, 'dribbles_cmp': 0,
            'pressures': 0, 'high_pressures': 0, 'counterpressures': 0,
            'duels': 0, 'duels_won': 0,
            'interceptions': 0, 'ball_recoveries': 0, 'blocks': 0, 'clearances': 0,
            'fouls_committed': 0, 'fouls_won': 0,
            'dispossessed': 0, 'miscontrols': 0,
        }
    acc = defaultdict(new_acc)

    for season_id, season_name in seasons_to_check:
        print(f"Loading {season_name} ...", end=' ', flush=True)
        matches = sb.matches(competition_id=11, season_id=season_id)
        barca_matches = matches[
            matches['home_team'].str.contains('Barcelona', na=False) |
            matches['away_team'].str.contains('Barcelona', na=False)
        ]

        for _, match in barca_matches.iterrows():
            try:
                ev = sb.events(match_id=match['match_id'])
                barca_team = [t for t in ev['team'].unique() if 'Barcelona' in str(t)]
                if not barca_team:
                    continue
                barca_team = barca_team[0]
                bev = ev[ev['team'] == barca_team].copy()
                if 'player' not in bev.columns:
                    continue

                # helper to coerce location -> x
                def xcoord(col):
                    return bev[col].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
                def endx(col):
                    return bev[col].apply(lambda l: l[0] if isinstance(l, list) else np.nan)

                bev['_x'] = xcoord('location')

                for player, pev in bev.groupby('player'):
                    if not isinstance(player, str):
                        continue
                    key = (season_name, player)
                    a = acc[key]
                    a['apps'].add(match['match_id'])
                    a['minutes_proxy'] += len(pev)

                    # PASSES
                    passes = pev[pev['type'] == 'Pass']
                    if len(passes):
                        a['passes'] += len(passes)
                        cmp_mask = passes['pass_outcome'].isna()
                        a['passes_cmp'] += cmp_mask.sum()
                        sx = passes['location'].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
                        ex = passes['pass_end_location'].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
                        a['prog_passes'] += ((ex - sx) > 10).sum()
                        a['final_third_passes'] += (ex >= 80).sum()
                        if 'pass_shot_assist' in passes:
                            a['key_passes'] += passes['pass_shot_assist'].fillna(False).sum()
                        if 'pass_goal_assist' in passes:
                            a['assists'] += passes['pass_goal_assist'].fillna(False).sum()
                        if 'pass_through_ball' in passes:
                            a['through_balls'] += (passes['pass_through_ball'] == True).sum()
                        if 'pass_cross' in passes:
                            a['crosses'] += (passes['pass_cross'] == True).sum()

                    # SHOTS
                    shots = pev[pev['type'] == 'Shot']
                    if len(shots):
                        a['shots'] += len(shots)
                        a['goals'] += (shots['shot_outcome'] == 'Goal').sum()
                        a['xg'] += shots['shot_statsbomb_xg'].fillna(0).sum()
                        a['shots_on_target'] += shots['shot_outcome'].isin(['Goal','Saved']).sum()

                    # CARRIES
                    carries = pev[pev['type'] == 'Carry']
                    if len(carries):
                        a['carries'] += len(carries)
                        cx = carries['location'].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
                        cex = carries['carry_end_location'].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
                        a['prog_carries'] += ((cex - cx) > 10).sum()

                    # DRIBBLES
                    dribs = pev[pev['type'] == 'Dribble']
                    if len(dribs):
                        a['dribbles'] += len(dribs)
                        a['dribbles_cmp'] += (dribs['dribble_outcome'] == 'Complete').sum()

                    # PRESSURES
                    press = pev[pev['type'] == 'Pressure']
                    if len(press):
                        a['pressures'] += len(press)
                        px = press['location'].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
                        a['high_pressures'] += (px >= 70).sum()
                        if 'counterpress' in press:
                            a['counterpressures'] += press['counterpress'].fillna(False).sum()

                    # DUELS / DEFENSIVE
                    duels = pev[pev['type'] == 'Duel']
                    if len(duels):
                        a['duels'] += len(duels)
                        a['duels_won'] += duels['duel_outcome'].isin(
                            ['Won','Success','Success In Play','Success Out']).sum()
                    a['interceptions']   += (pev['type'] == 'Interception').sum()
                    a['ball_recoveries'] += (pev['type'] == 'Ball Recovery').sum()
                    a['blocks']          += (pev['type'] == 'Block').sum()
                    a['clearances']      += (pev['type'] == 'Clearance').sum()
                    a['fouls_committed'] += (pev['type'] == 'Foul Committed').sum()
                    a['fouls_won']       += (pev['type'] == 'Foul Won').sum()
                    a['dispossessed']    += (pev['type'] == 'Dispossessed').sum()
                    a['miscontrols']     += (pev['type'] == 'Miscontrol').sum()
            except Exception:
                continue
        print("done")

    # --- Flatten to a tidy dataframe ---
    rows = []
    for (season, player), a in acc.items():
        apps = len(a['apps'])
        if apps == 0:
            continue
        passes = a['passes']; shots = a['shots']; dribs = a['dribbles']
        duels = a['duels']; press = a['pressures']
        rows.append({
            'Season': season, 'Manager': managers[season], 'Player': player,
            'Apps': apps,
            'Goals': int(a['goals']), 'xG': round(a['xg'], 2),
            'Goals/90app': round(a['goals']/apps, 2),
            'xG/app': round(a['xg']/apps, 2),
            'Shots/app': round(shots/apps, 1),
            'SoT %': round(a['shots_on_target']/shots*100, 1) if shots else 0,
            'Assists': int(a['assists']),
            'Key Passes/app': round(a['key_passes']/apps, 2),
            'Passes/app': round(passes/apps, 1),
            'Pass %': round(a['passes_cmp']/passes*100, 1) if passes else 0,
            'Prog Passes/app': round(a['prog_passes']/apps, 1),
            'Final Third Passes/app': round(a['final_third_passes']/apps, 1),
            'Through Balls': int(a['through_balls']),
            'Crosses': int(a['crosses']),
            'Carries/app': round(a['carries']/apps, 1),
            'Prog Carries/app': round(a['prog_carries']/apps, 1),
            'Dribbles/app': round(dribs/apps, 1),
            'Dribble %': round(a['dribbles_cmp']/dribs*100, 1) if dribs else 0,
            'Pressures/app': round(press/apps, 1),
            'High Press %': round(a['high_pressures']/press*100, 1) if press else 0,
            'Counterpress/app': round(a['counterpressures']/apps, 1),
            'Duel Win %': round(a['duels_won']/duels*100, 1) if duels else 0,
            'Interceptions/app': round(a['interceptions']/apps, 1),
            'Ball Recoveries/app': round(a['ball_recoveries']/apps, 1),
            'Fouls Won/app': round(a['fouls_won']/apps, 1),
            'Dispossessed/app': round(a['dispossessed']/apps, 1),
            'Miscontrols/app': round(a['miscontrols']/apps, 1),
            'Activity (events)': a['minutes_proxy'],
        })

    df_players = pd.DataFrame(rows).sort_values(['Season','Activity (events)'],
                                                ascending=[True, False])
    df_players.to_csv(CACHE, index=False)
    print(f"\n✓ Saved {len(df_players)} player-seasons to {CACHE}")

# Quick sanity check — top contributors per season by activity
print("\n=== TOP 3 BY ACTIVITY PER SEASON ===")
for s in df_players['Season'].unique():
    top = df_players[df_players['Season']==s].head(3)
    print(s, '|', ', '.join(f"{r.Player} ({r.Goals}g, {r['Pass %']}%)" for _, r in top.iterrows()))

# Also export for download
from google.colab import files
files.download(CACHE)
