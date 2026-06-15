# The Trap of Continuity — FC Barcelona 2005–2019

**A football analytics study of the gap between controlling a game and winning the ones that matter.**
Built from StatsBomb Open Data across 449 La Liga matches, four extraction layers, two computed monitoring KPIs, and an opponent-adjusted stress test.

Author: **Daniel Ferreira** — [linkedin.com/in/daniel-ferreira-0858103b6](https://www.linkedin.com/in/daniel-ferreira-0858103b6)
Data: StatsBomb Open Data (La Liga) · Tools: `statsbombpy`, `pandas`, `matplotlib`, `mplsoccer`

---

## The argument in one paragraph

Barcelona's possession identity did not decline between 2005 and 2019 — and that was the problem. The **control structure** (pass completion, volume, press-resistance) stayed at elite level under five head coaches because it was carried by a stable, ageing technical core. Over the same period the **threat structure** (chance quality, box supply, scoring breadth, ball progression) is shown by the data to have depended on a small number of specific player functions. Recruitment repeatedly protected the control structure while failing to regenerate those threat functions as their carriers aged or left — and because the club's most-trusted metrics measured control, the decay of threat stayed invisible until the team could control almost any match while threatening in only one channel.

## Headline findings (all reproducible from `/code`)

| Finding | Number | Source |
|---|---|---|
| Pass completion peaked **after** Guardiola | 87.2% (2012–14) vs 85.9% (Pep era) | `barca_ultra_CORRECTED.csv` |
| Messi's individual share of box supply, late-era peak | **28.8% (2017/18), 29.2% (2018/19)** | `barca_combos_CORRECTED.csv` |
| #2 box-supplier volume, Neymar's last season → after | **144 → 69** entries | `barca_combos_CORRECTED.csv` |
| Barça xG vs Top-6 opposition | **−21%** (pass completion moves −0.1%) | `barca_opponent_tier_summary.csv` |
| Opponent xG vs Top-6 opposition | **+35%** | `barca_opponent_tier_summary.csv` |
| Largest Control–Threat Gap readings | 2010/11 (+1.58), 2012/13 (+1.47), 2018/19 (+1.00) | computed, `/code` |

## Two monitoring KPIs (a Sporting Director's "Monday Audit")

1. **Control–Threat Gap** — z-scored control index minus z-scored threat index, per season. A rising positive gap means possession is buying less danger: an early-warning signal that fires in 2012/13 and 2018/19, the two stagnation windows. *Honest nuance the KPI surfaced:* it also fires at the 2010/11 peak (+1.58), because even then control ran ahead of chance creation — elite finishing hid it. The KPI tells you which layer your results are coming from.
2. **Threat Concentration Index** — top-supplier share of box entries + second-supplier volume, per season. It shows the attack *hollowing beneath* Messi (his share rising to 29% while the #2 supplier's volume halves) rather than concentrating among three players. This replaces an earlier, incorrect "top-three concentration spiked above 60%" claim — see *Data integrity* below.

## Data integrity note (read this)

The original extraction inverted two StatsBomb season IDs (`season_id=1` is **2017/18**, `season_id=2` is **2016/17**; the pipeline had them swapped). The fault was caught by **validating against player careers** — Neymar, Dembélé, Coutinho and Paulinho cannot appear in the seasons the mislabelled data placed them in. Every file in `/data` ending `_CORRECTED` reflects the fixed mapping, and one earlier published claim was retracted as a result. The project's credibility position is not that the pipeline never erred; it is that the error was found *through the data itself* and the argument was rebuilt stronger from corrected files.

## Repository structure

```
.
├── report/
│   └── barca-trap-of-continuity-V6-FINAL.html   # the full report (open in any browser)
├── data/
│   ├── barca_ultra_CORRECTED.csv                # team-season metrics (50+), 449 matches
│   ├── barca_players_CORRECTED.csv              # player-season metrics
│   ├── barca_per90_CORRECTED.csv                # true per-90 (minutes via lineups+subs), 286 player-seasons
│   ├── barca_combos_CORRECTED.csv               # pass-combination links (3,134), with into-box counts
│   ├── barca_opponent_match_level.csv           # 449 match rows, opponent-tiered (0 nulls)
│   ├── barca_opponent_tier_summary.csv          # Top-6 vs Rest aggregates
│   ├── barca_opponent_tier_by_manager.csv       # tier splits by manager
│   ├── barca_opponent_tier_by_season.csv        # tier splits by season
│   ├── barca_player_by_opponent_tier.csv        # player metrics by opponent tier
│   ├── kpi_control_threat_gap.csv               # computed KPI 1 output
│   └── kpi_threat_concentration.csv             # computed KPI 2 output
└── code/
    ├── kpi_reproduction.py                      # regenerates both KPIs + the Top-6 stress test
    ├── barca_player_extraction.py               # Colab: player-season extraction
    └── barca_layer3_extraction.py               # Colab: per-90 (minutes) + pass-combination extraction
```

## Reproduce the findings

```bash
pip install pandas
cd data
python ../code/kpi_reproduction.py
```

This prints the Control–Threat Gap series, the Threat Concentration table, and the Top-6 vs Rest stress test — every number in the report's headline sections regenerates from the public CSVs.

To re-run the raw extraction from StatsBomb (≈20–30 min each, requires `statsbombpy` and a Colab/Drive mount as noted in the scripts):

```bash
pip install statsbombpy mplsoccer pandas
python code/barca_layer3_extraction.py   # per-90 + combinations
```

## Scope & limitations (stated plainly)

- **La Liga only**; StatsBomb open coverage is uneven by season (17 matches in 2005/06, 31–38 in prime years) — earliest figures are indicative.
- **No transfer fees, wages, or internal club records.** Recruitment claims are evidence-backed *interpretation* unless tied to a measured on-pitch change; the report labels every claim with one of five evidence levels (proven / strongly supported / plausible interpretation / open question / retracted).
- **Per-90** is derived from lineups + substitution events (no minutes field exists in the open data); it is not possession- or opposition-adjusted except in the Top-6 split.
- **Top-6** is defined by final league table, which is endogenous and form-blind; pre-match Elo or rolling table position is the named upgrade path.
- **Knockout collapses** (UCL) are *not* used as evidence — UCL data was not extracted; that connection is flagged as an open question only.

## Methodology summary

Four extraction layers from StatsBomb Open Data: (1) team event aggregates, 50+ metrics; (2) per-90 player metrics with minutes derived from Starting XI + Substitution events; (3) completed-pass combination links with box/final-third end-locations; (4) match-level opponent-tiered metrics. KPIs use z-scores computed within the 14-season sample (self-relative, i.e. a club-internal audit tool rather than a cross-league index). Causal language is used only where a mechanism is directly visible in the data.

---

*This repository accompanies the report. The visual chart scripts and the regenerated 50-metric dashboard can be added on request; the two KPI modules above already reproduce every headline figure.*
