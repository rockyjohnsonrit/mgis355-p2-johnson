"""Build data/season_features.csv: for each past salary season (2000-2025), the hitter's record INCLUDING that season,
so the saved model can say what he was worth after playing it. Same feature definitions as the model's rows.
Usage: python build_season_values.py path/to/Batting.csv"""
import sys
import numpy as np, pandas as pd

COUNTS = ["G", "AB", "H", "2B", "3B", "HR", "RBI", "SB", "BB", "SO", "HBP", "SF", "SH"]

def block(prefix, t):
    pa = t.AB + t.BB + t.HBP + t.SF + t.SH
    ab, ob = t.AB, t.AB + t.BB + t.HBP + t.SF
    avg = t.H / ab if ab else np.nan
    obp = (t.H + t.BB + t.HBP) / ob if ob else np.nan
    slg = (t.H + t["2B"] + 2 * t["3B"] + 3 * t.HR) / ab if ab else np.nan
    out = {f"{prefix}_PA": int(pa)}
    out.update({f"{prefix}_{k}": int(t[k]) for k in ["H", "HR", "RBI", "SB", "BB", "SO"]})
    out.update({f"{prefix}_AVG": round(avg, 4), f"{prefix}_OBP": round(obp, 4), f"{prefix}_SLG": round(slg, 4), f"{prefix}_OPS": round(obp + slg, 4)})
    return out

bat = pd.read_csv(sys.argv[1])
bat = {p: d.set_index("yearID") for p, d in bat.groupby(["playerID", "yearID"])[COUNTS].sum().reset_index().groupby("playerID")}
master = pd.read_csv("data/master_salary_batting_2000_2026.csv", keep_default_na=False, na_values=[""])

rows = []
for m in master[master.yearID <= 2025].itertuples():
    h = bat.get(m.playerID)
    if h is None or m.yearID not in h.index:
        continue                                   # did not bat that season
    t = m.yearID
    known = h[h.index <= t]
    last3 = known[known.index >= t - 2]
    row = {"playerID": m.playerID, "season": t, "prev_G": int(h.loc[t, "G"]), **block("prev", h.loc[t, COUNTS])}
    row.update(l3_seasons=len(last3), **block("l3", last3[COUNTS].sum()))
    row.update(career_seasons=len(known), **block("career", known[COUNTS].sum()))
    row["ops_trend"] = round(row["prev_OPS"] - row["l3_OPS"], 4)
    row.update(age=m.age + 1, service_proxy=m.service_proxy + 1)      # age and service going into the next season
    rows.append(row)
out = pd.DataFrame(rows)
out.to_csv("data/season_features.csv", index=False)
print("hitter-seasons:", len(out))

# check: these must equal the master's own features for the following salary year, where that row exists
nxt = master.assign(season=master.yearID - 1)
j = out.merge(nxt, on=["playerID", "season"], suffixes=("", "_m"))
cols = [c for c in out.columns if c + "_m" in j.columns and c not in ("age", "service_proxy")]
bad = {c: int((~np.isclose(j[c], j[c + "_m"], atol=2e-4, equal_nan=True)).sum()) for c in cols}
print("rows compared with the master:", len(j), "| columns:", len(cols), "| mismatches:", sum(bad.values()), {k: v for k, v in bad.items() if v})
