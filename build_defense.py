"""Defence is NOT a model feature. This script (1) tags each 2027 hitter with his 2026 Fielding Run Value for the app's
disclaimer and (2) checks whether the model's misses on the test years line up with defence the season before.
Run after model.ipynb. Reads data/savant_frv_2016_2026.csv (Baseball Savant Fielding Run Value, one row per fielder-season)."""
import json, re, unicodedata
import numpy as np, pandas as pd

STRONG, WEAK = 5, -5          # fielding runs against average
AVG26 = 4882170

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s))

f = pd.read_csv("data/savant_frv_2016_2026.csv", encoding="utf-8-sig")
f["key"] = [norm(" ".join(n.split(", ")[::-1])) for n in f["name"]]

# 2027 hitters: Savant id comes from the 2026 batting file
sv = pd.read_csv("data/savant_hitters_2026.csv"); sv["key"] = [norm(" ".join(n.split(", ")[::-1])) for n in sv["name"]]
o = pd.read_csv("data/offers_2027.csv"); now = f[f.season == 2026].set_index("id")
rows = []
for r in o.itertuples():
    hit = sv[sv.player_id == 571970] if r.playerID == "muncyma01" else sv[sv.key == norm(r.name)]
    assert len(hit) == 1, r.name
    i = int(hit.player_id.iloc[0])
    if i in now.index:
        rows.append({"playerID": r.playerID, "frv_2026": round(float(now.loc[i, "total_runs"]), 1), "innings_2026": int(now.loc[i, "outs_total"] / 3)})
pd.DataFrame(rows).to_csv("data/defense_2026.csv", index=False)
print("2027 hitters:", len(o), "| with a 2026 fielding record:", len(rows))

# test years: link by name, skipping names shared by two players
m = pd.read_csv("data/master_salary_batting_2000_2026.csv", keep_default_na=False, na_values=[""])
m = m[m.yearID >= 2017].assign(key=lambda d: [norm(f"{a}{b}") for a, b in zip(d.nameFirst, d.nameLast)])
shared = set(m.groupby("key").playerID.nunique().loc[lambda s: s > 1].index) | set(f.groupby("key").id.nunique().loc[lambda s: s > 1].index)
link = m[~m.key.isin(shared)][["playerID", "key"]].drop_duplicates().merge(f[~f.key.isin(shared)][["key", "id"]].drop_duplicates(), on="key")
t = pd.read_csv("data/history_predictions.csv").query("yearID >= 2019")
n_test = len(t)
t = t.merge(link[["playerID", "id"]], on="playerID").merge(f.assign(yearID=f.season + 1)[["id", "yearID", "total_runs"]], on=["id", "yearID"])

rng = np.random.default_rng(0)
check = {"test_rows": n_test, "rows_with_defence": int(len(t)), "strong": STRONG, "weak": WEAK}
for col, name, d in [("pA", "worth", t), ("pB", "expected", t[t.prev_logshare.notna()])]:
    d = d.assign(res=d.y - d[col])                     # log(actual / estimate)
    gap = lambda x: x.res[x.total_runs >= STRONG].mean() - x.res[x.total_runs <= WEAK].mean()
    by_player = {p: x for p, x in d.groupby("playerID")}; ids = list(by_player)
    boot = [gap(pd.concat([by_player[i] for i in rng.choice(ids, len(ids))])) for _ in range(1000)]   # resample players, not rows
    check[name] = {"n": int(len(d)), "n_strong": int((d.total_runs >= STRONG).sum()), "n_weak": int((d.total_runs <= WEAK).sum()),
                   "strong_vs_estimate": float(np.exp(d.res[d.total_runs >= STRONG].mean())),
                   "weak_vs_estimate": float(np.exp(d.res[d.total_runs <= WEAK].mean())),
                   "strong_over_weak": float(np.exp(gap(d))), "ci95": [float(np.exp(v)) for v in np.percentile(boot, [2.5, 97.5])],
                   "correlation": float(d.total_runs.corr(d.res))}
    print(name, {k: (np.round(v, 3).tolist() if k != "n" else v) for k, v in check[name].items()})
json.dump(check, open("data/defense_check.json", "w"), indent=1)
