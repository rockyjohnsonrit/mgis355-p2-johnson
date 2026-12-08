"""Tag each 2027 offer hitter with what the extension and 2026 free agent files say about 2027. Display only: nothing here is a model feature.
Usage: python build_contract_status.py extensions.csv free_agency_workbook.xlsx   (reads every year tab from 2000 to 2027)"""
import csv, re, sys, unicodedata
import openpyxl
import pandas as pd

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s))

def table(path):
    rows = list(csv.reader(open(path, encoding="utf-8-sig", errors="replace")))
    h = next(i for i, r in enumerate(rows) if r and r[0] == "Player")
    return [dict(zip([c.strip() for c in rows[h]], r)) for r in rows[h + 1:]]

ALIAS = {"ceddanerafaela": "ceddannerafaela"}   # spelling in the extensions file

def player(r):
    last, _, first = r["Player"].partition(", ")
    return ALIAS.get(norm(first + last), norm(first + last))

def end_year(term):
    t = re.match(r"\s*(\d{4})(?:\.0)?(?:\s*-\s*(\d{2,4}))?", str(term or ""))
    if not t:
        return None
    if not t[2]:
        return int(t[1])
    return int(t[2]) if len(t[2]) == 4 else 2000 + int(t[2])

# free agency workbook: one tab per off-season. A player's LATEST appearance replaces anything older.
wb = openpyxl.load_workbook(sys.argv[2], read_only=True, data_only=True)
latest = {}
for year in range(2000, 2028):
    rows = list(wb[str(year)].iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r and str(r[0]).strip() == "Player")
    head = [re.sub(r"\s+", " ", str(c or "")).strip() for c in rows[h]]
    section = "signed"
    for r in rows[h + 1:]:
        d = dict(zip(head, r)); name = str(d.get("Player") or "").strip()
        if ", " not in name:
            if name:
                section = name.lower()
            continue
        if str(d.get("Pos'n") or "").startswith(("rhp", "lhp")) and not name.startswith("Ohtani"):   # two-way player listed as a pitcher
            continue
        years = float(d["Years"]) if str(d.get("Years") or "").replace(".", "").isdigit() else 0
        latest[player({"Player": name})] = dict(year=year, section=section, years=years, end=end_year(d.get("Term")), option=bool(str(d.get("Option") or "").strip()))

ext = {}
for r in table(sys.argv[1]):
    if ", " in r["Player"] and r["Final Year"].strip().isdigit() and (not r["Pos"].startswith(("rhp", "lhp")) or "dh" in r["Pos"]):
        k = player(r)
        new = (int(r["Final Year"]), int(r["First Year"] or 0), bool(r["Option"].strip()))
        ext[k] = max(ext.get(k, new), new)

def status_for(k):
    f, e = latest.get(k), ext.get(k)
    if e and f and e[1] < f["year"]:      # extension that began before a later trip to free agency
        e = None
    if e and e[0] >= 2027:
        return f"Signed through {e[0]} (extension)"
    if f and f["year"] == 2027:
        if f["section"].startswith("retired"):
            return "Retired"
        if f["years"] >= 1 and f["end"]:
            return f"Signed through {f['end']} (2026-27 free agent deal)"
        return "Free agent, no major league deal as of 12/2/26"
    if f and f["years"] >= 1 and f["end"] and f["end"] >= 2027:
        return f"Signed through {f['end']} ({f['year'] - 1}-{str(f['year'])[2:]} free agent deal)"
    if (e and e[0] == 2026 and e[2]) or (f and f["end"] == 2026 and f["option"]):
        return "Option for 2027, outcome not on file"
    return "No contract on file for 2027"

offers = pd.read_csv("data/offer_rows_2027.csv")
out = [(pid, name, status_for(norm(name))) for pid, name in zip(offers.playerID, offers["name"])]
pd.DataFrame(out, columns=["playerID", "name", "contract_2027"]).to_csv("data/contract_status_2027.csv", index=False)
print(pd.Series([x[2].split(" (")[0].split(" through")[0].split(",")[0] for x in out]).value_counts().to_string())
