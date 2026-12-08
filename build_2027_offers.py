"""Build data/offer_rows_2027.csv: one row per hitter with 250+ PA in 2026 (Baseball Savant), a 2026 salary and a Lahman history.
Usage: python build_2027_offers.py path/to/Batting.csv   (the Lahman file, seasons through 2025)"""
import re, sys, unicodedata
import numpy as np, pandas as pd

MIN_PA = 250
SAME_NAME = {571970: "muncyma01"}   # Savant id -> Lahman id where two players share a name
COUNTS = ["G", "AB", "H", "2B", "3B", "HR", "RBI", "SB", "BB", "SO", "HBP", "SF", "SH"]

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s)
    return re.sub(r"[^a-z]", "", s)

def rates(t):
    avg = t.H / t.AB
    obp = (t.H + t.BB + t.HBP) / (t.AB + t.BB + t.HBP + t.SF)
    slg = (t.H + t["2B"] + 2 * t["3B"] + 3 * t.HR) / t.AB
    return avg, obp, slg

def block(prefix, t):
    t = t.copy(); t["PA"] = t.AB + t.BB + t.HBP + t.SF + t.SH
    avg, obp, slg = rates(t)
    out = {f"{prefix}_{k}": int(t[k]) for k in ["PA", "H", "HR", "RBI", "SB", "BB", "SO"]}
    out.update({f"{prefix}_AVG": round(avg, 4), f"{prefix}_OBP": round(obp, 4), f"{prefix}_SLG": round(slg, 4), f"{prefix}_OPS": round(obp + slg, 4)})
    return out

bat = pd.read_csv(sys.argv[1])
bat = bat[bat.yearID <= 2025].groupby(["playerID", "yearID"])[COUNTS].sum()   # sum stints
master = pd.read_csv("data/master_salary_batting_2000_2026.csv", keep_default_na=False, na_values=[""])
now = master[master.yearID == 2026].copy()
now["key"] = [norm(f"{a}{b}") for a, b in zip(now.nameFirst, now.nameLast)]
sv = pd.read_csv("data/savant_hitters_2026.csv")
sv = sv[sv.PA >= MIN_PA]
old_team = pd.read_csv("data/qualified_hitters_2026.csv").dropna(subset=["playerID"])
old_team = dict(zip(old_team.playerID, old_team[[c for c in old_team.columns if c.lower().startswith("team")][0]]))

rows, skipped = [], []
for _, s in sv.iterrows():
    last, first = s["name"].split(", ", 1)
    hit = now[now.key == norm(first + last)]
    if s.player_id in SAME_NAME:
        hit = now[now.playerID == SAME_NAME[s.player_id]]
    if len(hit) != 1 or hit.playerID.iloc[0] not in bat.index.get_level_values(0):
        skipped.append((s["name"], len(hit))); continue
    m = hit.iloc[0]; pid = m.playerID
    new = s[COUNTS].astype(float)
    hist = bat.loc[pid]
    last3 = hist[hist.index >= 2024]
    row = {"playerID": pid, "salary_year": 2027, "name": f"{m.nameFirst} {m.nameLast}", "team_2026": old_team.get(pid, ""), "pos_2026": str(m.pos).upper()}
    prev = block("prev", new); row["prev_G"] = int(new.G); row.update(prev)
    row["l3_seasons"] = len(last3) + 1; row.update(block("l3", last3[COUNTS].sum() + new))
    row["career_seasons"] = len(hist) + 1; row.update(block("career", hist[COUNTS].sum() + new))
    row["ops_trend"] = round(row["prev_OPS"] - row["l3_OPS"], 4)
    row.update(age=int(m.age) + 1, service_proxy=int(2027 - m.debutYear), salary_2026=int(m.salary),
               salary_share_2026=m.salary_share, salary_adj_avg_2026=m.salary_adj_avg)
    rows.append(row)

out = pd.DataFrame(rows).sort_values("name")
dupes = out.playerID[out.playerID.duplicated()].tolist()
assert not dupes, f"same player matched twice: {dupes}"
out.to_csv("data/offer_rows_2027.csv", index=False)
print("Savant hitters:", len(sv), "| offer rows:", len(out), "| 6+ years since debut:", int((out.service_proxy >= 6).sum()), "| skipped:", len(skipped))
print("skipped (name, number of 2026 salary matches):", skipped)
