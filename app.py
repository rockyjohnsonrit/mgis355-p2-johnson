"""Hitter pay-range calculator. Loads the saved models from model.joblib; never trains. Training happens in model.ipynb."""
import json
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import sklearn
import streamlit as st

import cards

HERE = Path(__file__).resolve().parent
st.set_page_config(page_title="Hitter pay range calculator", layout="wide")
D = "\\$"   # a bare $ pair is read as a formula by Streamlit's Markdown; escape every dollar sign in text


@st.cache_data
def load_info():
    return json.loads((HERE / "model_info.json").read_text())


@st.cache_data
def load_tables():
    return pd.read_csv(HERE / "data/offers_2027.csv"), pd.read_csv(HERE / "data/lookup_predictions.csv")


@st.cache_resource
def load_models():
    return joblib.load(HERE / "model.joblib")


info = load_info()
if sklearn.__version__ != info["sklearn_version"]:      # a saved model only loads reliably under the version that saved it
    st.error(f"**Wrong environment.** The models were saved with scikit-learn {info['sklearn_version']}, but this app is running "
             f"{sklearn.__version__}. Install the versions in requirements.txt.")
    st.stop()
models = load_models(); offers, look = load_tables()
offers = offers.merge(pd.read_csv(HERE / "data/contract_status_2027.csv")[["playerID", "contract_2027"]], on="playerID", how="left")
AVG26 = info["avg26"]; M = info["metrics"]
H1, H2 = info["band_log_halfwidth"]["out1"], info["band_log_halfwidth"]["out2"]
usd = lambda p: float(np.exp(p) * AVG26 / 1e6)                       # log share -> $ millions, 2026 dollars
m = lambda x: f"{D}{x:,.1f}M"
R1, R2 = "Output 1: boosting (stats only)", "Output 2: boosting (stats + last salary)"
BASE1, REP = "Output 1 baseline (service x RBI/HR/AVG)", "Output 2 baseline: repeat last year (has prior salary)"

NAVY, RED, GREY = "#14365d", "#c0392b", "#b8c2cf"
ir = info["input_ranges"]
sv = pd.DataFrame(info["by_service"]).set_index("svc"); yr = pd.DataFrame(info["by_year"]).set_index("yearID")
worst = sv["output 1"].idxmax()
tested = pd.read_csv(HERE / "data/history_predictions.csv").query("yearID >= 2019")
share_higher = float((tested.y > tested.pA).mean()); typical_higher = float(np.exp((tested.y - tested.pA).median()) - 1)

st.html(cards.CSS)
st.title("Hitter pay range calculator")
st.markdown("For a front-office analyst deciding **what to offer a hitter for 2027**.")


def history(pid):
    p = look[look.playerID == pid].sort_values("yearID").copy()
    p["Paid"] = p.salary_adj_avg / 1e6
    p["Worth"] = np.exp(p.pA) * AVG26 / 1e6
    return p


def pay_chart(p, extra=()):
    """Pay against stats-based worth, season by season; `extra` adds the 2027 estimate and asking price."""
    long = p.melt("yearID", ["Paid", "Worth"], "series", "value").dropna()
    at_min = set(p[p.at_min].yearID)
    if extra:
        long = pd.concat([long, pd.DataFrame(extra, columns=["yearID", "series", "value"])])
    keys = ["Paid", "Worth", "Asking"] if extra else ["Paid", "Worth"]
    colour = alt.Color("series:N", title=None, legend=alt.Legend(orient="top", labelFontSize=13),
                       scale=alt.Scale(domain=keys, range=[NAVY, "#e08a1e", RED][:len(keys)]))
    long["shown"] = [("League minimum" if s == "Paid" and y in at_min else f"${v:,.1f}M") for y, s, v in zip(long.yearID, long.series, long.value)]
    long["rough"] = [bool(s == "Worth" and y in set(p[p.rough].yearID)) for y, s in zip(long.yearID, long.series)]
    base = alt.Chart(long)
    lines = base.mark_line(point=alt.OverlayMarkDef(size=90), strokeWidth=3).encode(
        x=alt.X("yearID:O", title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("value:Q", title="$ millions"), color=colour,
        tooltip=[alt.Tooltip("yearID:O", title="Season"), alt.Tooltip("series:N", title=""), alt.Tooltip("shown:N", title="Amount")])
    tags = base.transform_filter(alt.datum.shown == "League minimum").mark_text(dy=15, fontSize=11, color=NAVY).encode(
        x="yearID:O", y="value:Q", text=alt.value("League min"))
    hollow = base.transform_filter((alt.datum.series == "Worth") & (alt.datum.rough == True)).mark_point(
        size=90, filled=True, fill="white", stroke="#e08a1e", strokeWidth=2.5, opacity=1).encode(x="yearID:O", y="value:Q")
    return (lines + hollow + tags).properties(height=300)


# ------------------------------------------------------------------ pick the case
c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
k1, k2 = st.columns(2)
hide = k1.checkbox("Hide hitters already signed through 2027")
hide_min = k2.checkbox("Hide hitters who made the minimum in 2026", value=True)
pool = offers[~offers.contract_2027.str.startswith("Signed")] if hide else offers
if hide_min:
    pool = pool[~pool.min_2026]
name = c1.selectbox(f"Hitter ({len(pool)} available)", pool.sort_values("name").name)
r = offers[offers.name == name].iloc[0]
ask = c2.number_input("Asking price ($M)", min_value=0.5, max_value=80.0, step=0.5,
                      value=float(np.clip(round(usd(r.pB) if r.min_2026 else r.salary_2026 / 1e6, 1), 0.5, 80.0)), key=f"ask_{r.playerID}")

exp2, worth, paid = usd(r.pB), usd(r.pA), r.salary_2026 / 1e6
lo1, hi1 = usd(r.pA - H1), usd(r.pA + H1)
ratio = ask / exp2
signed = r.contract_2027.startswith("Signed")
at_min = bool(r.min_2026)
outside = [k for k in ("service_proxy", "age", "prev_PA", "prev_HR", "prev_RBI", "prev_OPS") if not ir[k][0] <= float(r[k]) <= ir[k][1]]

dfs = pd.read_csv(HERE / "data/defense_2026.csv").set_index("playerID")
chk = json.loads((HERE / "data/defense_check.json").read_text())
premium = chk["worth"]["strong_over_weak"] - 1

team = "" if pd.isna(r.team_2026) else str(r.team_2026)
left, right = st.columns([1, 1.8], gap="large")
with left:
    st.html(cards.card(r["name"], str(r.pos_2026), team, int(r.age), r.contract_2027,
                       [("HR", int(r.prev_HR)), ("RBI", int(r.prev_RBI)), ("AVG", f"{r.prev_AVG:.3f}".lstrip("0")),
                        ("OBP", f"{r.prev_OBP:.3f}".lstrip("0")), ("SLG", f"{r.prev_SLG:.3f}".lstrip("0")), ("OPS", f"{r.prev_OPS:.3f}".lstrip("0"))]))
with right:
    gap = worth - paid
    if at_min:
        st.success(f"### Worth {m(worth)}, paid the league minimum\nHis stats support far more than he made.")
    elif abs(gap) < 1:
        st.info("### Playing in line with his pay\nHis stats are worth about what he made.")
    else:
        way, box = ("better", st.success) if gap > 0 else ("worse", st.error)
        clear = not lo1 <= paid <= hi1
        note = "" if clear else " The gap is within the model's normal error, so treat it as a lean."
        if way == "worse" and not clear:
            note += " The stats estimate also tends to run low."
        box(f"### {'Playing' if clear else 'Leaning'} {way} than his pay\nHis stats are worth **{m(abs(gap))} {'more' if gap > 0 else 'less'}** than he made.{note}")

    # ------------------------------------------------------------------ the three numbers
    a_, b_, c_ = st.columns(3)
    with a_.container(border=True):
        st.metric("Worth, based on his stats", f"${worth:,.1f}M")
        st.caption(f"Typical miss {m(M[R1]['$MAE_M'])} · range {m(lo1)} to {m(hi1)}")
    with b_.container(border=True):
        st.metric("Paid in 2026", "League minimum" if at_min else f"${paid:,.1f}M")
    with c_.container(border=True):
        st.metric("Asking price", f"${ask:,.1f}M", f"{'+' if ask >= worth else '-'}${abs(ask - worth):,.1f}M vs worth", delta_color="inverse")
        st.caption(f"Market likely pays {m(exp2)} · typical miss {m(M[R2]['$MAE_M'])}")
    st.html(cards.gauge(worth, lo1, hi1, paid, ask, "MINIMUM" if at_min else f"${paid:,.1f}M"))
    if signed:
        st.info("**Already signed**, so there is no new offer to make.")
    elif at_min:
        st.warning("**Check his service time.** These estimates are for arbitration or free agent pay. If he is not eligible for arbitration yet, his club sets his pay.")
    elif ratio > 1.5:
        st.error(f"**Walk away or counter.** The ask is {ratio:.2f}x the expected market salary (limit 1.5x).")
    elif ratio > 1.0:
        st.warning(f"**Negotiate.** The ask is {ratio:.2f}x the expected market salary (limit 1.5x).")
    else:
        st.success("**Fair ask.** It is at or below the expected market salary.")
    if outside:
        st.caption("Some of his numbers are outside what the models were trained on.")
    with st.container(border=True):
        if r.playerID not in dfs.index:
            st.markdown("**Defence not included.** No 2026 fielding record (likely a designated hitter).")
        else:
            frv = float(dfs.loc[r.playerID, "frv_2026"])
            shown = f"{frv:+.1f} fielding runs in 2026"
            if frv >= chk["strong"]:
                st.markdown(f"**Defence not included. Strong fielder** ({shown}). The market has usually paid players like him more than this estimate.")
            elif frv <= chk["weak"]:
                st.markdown(f"**Defence not included. Weak fielder** ({shown}). Don't pay above the estimate for his glove.")
            else:
                st.markdown(f"**Defence not included. About average fielder** ({shown}).")

st.markdown("**What he was paid vs what that season was worth**")
st.altair_chart(pay_chart(history(r.playerID), [(2027, "Asking", ask)]), use_container_width=True, key=f"pay_{r.playerID}_{ask}")
st.caption("Orange above blue: he outplayed his pay that season. Hollow dot: rough value (early career or limited playing time). 2026 dollars.")

# ------------------------------------------------------------------ detail, one tab each
t1, t2, t3 = st.tabs(["Other hitters", "How good is it?", "Limits"])

with t1:
    span = look.groupby("playerID").agg(name=("name", "first"), first=("yearID", "min"), last=("yearID", "max")).sort_values(["name", "first"])
    ids = span.index.tolist()
    who = st.selectbox(f"Look up any hitter ({len(ids):,})", ids, index=None, placeholder="Type a name",
                       format_func=lambda i: f"{span.loc[i, 'name']} ({span.loc[i, 'first']}-{span.loc[i, 'last']})")
    if who is not None:
        p = history(who)
        st.altair_chart(pay_chart(p), use_container_width=True, key=f"look_{who}")
        with st.expander("Season by season"):
            show = pd.DataFrame({"Season": p.yearID.astype(int).astype(str), "Paid ($M)": ["League minimum" if lm else f"{v:.1f}" for v, lm in zip(p.Paid, p.at_min)],
                                 "Worth ($M)": p.Worth.map(lambda v: "—" if pd.isna(v) else f"{v:.1f}"),
                                 "How far to trust it": ["no value" if pd.isna(v) else ("rough" if x else "solid") for v, x in zip(p.Worth, p.rough)]})
            st.dataframe(show, width="stretch", hide_index=True)
            st.caption("Each value uses his record including that season. Values through 2017 come from years the models trained on.")

with t2:
    gain1 = 1 - M[R1]["$MAE_M"] / M[BASE1]["$MAE_M"]; gain2 = 1 - M[R2]["$MAE_M"] / M[REP]["$MAE_M"]
    st.markdown("Tested on **2019-2026 salaries** the models never saw. Shorter bar = smaller miss.")
    x, z = st.columns(2)
    x.metric("Expected salary: typical miss", m(M[R2]["$MAE_M"]).replace("\\", ""), f"-{gain2:.0%} vs repeating last year", delta_color="inverse")
    z.metric("Stats worth: typical miss", m(M[R1]["$MAE_M"]).replace("\\", ""), f"-{gain1:.0%} vs simple rule", delta_color="inverse")
    rows = [("Expected salary (model)", R2, "model"), ("Repeat last year (baseline)", REP, "baseline"), ("Stats worth (model)", R1, "model"),
            ("Ridge (simple model)", "Output 1 simple model: ridge", "baseline"), ("Service + RBI/HR/AVG (baseline)", BASE1, "baseline"),
            ("Pay everyone the average", "Pay everyone the average", "baseline")]
    perf = pd.DataFrame([(n, M[k]["$MAE_M"], kind) for n, k, kind in rows], columns=["method", "miss", "kind"])
    base = alt.Chart(perf).encode(y=alt.Y("method:N", sort=None, title=None, axis=alt.Axis(labelLimit=260)), x=alt.X("miss:Q", title="Typical miss ($ millions)"))
    st.altair_chart((base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color("kind:N", legend=None, scale=alt.Scale(domain=["model", "baseline"], range=[NAVY, GREY])))
                     + base.mark_text(align="left", dx=5).encode(text=alt.Text("miss:Q", format=".2f"))).properties(height=240), use_container_width=True)
    st.markdown(f"**Weakest for hitters with {worst} years of service:** typically off by a factor of {np.exp(sv.loc[worst, 'output 1']):.2f}, "
                f"against {np.exp(sv['output 1'].min()):.2f} for the best group (stats model).")
    with st.expander("Full numbers"):
        full = pd.DataFrame([(n, M[k]["$MAE_M"], M[k]["$RMSE_M"], int(M[k]["n"])) for n, k, _ in rows], columns=["Method", "MAE ($M)", "RMSE ($M)", "Hitters"])
        st.dataframe(full.round(2), width="stretch", hide_index=True)
        st.caption("Miss in log units (0.40 is about 1.5x)")
        y1, y2 = st.columns(2)
        y1.dataframe(sv.rename(columns={"n": "hitters"}).round(2).fillna("—").astype(str).rename_axis("Years of service"), width="stretch")
        y2.dataframe(yr.rename(columns={"n": "hitters"}).round(2).fillna("—").astype(str).rename_axis("Test year"), width="stretch")

with t3:
    st.markdown(f"""
- **A screen, not a price.** Expect misses of a few million dollars.
- **The stats estimate runs low:** on 2019-2026, actual pay was higher {share_higher:.0%} of the time, by about {typical_higher:.0%} for the typical hitter. Don't call a hitter overpaid on a small gap.
- **Weakest group:** {worst} years of service.
- **Trained on:** ages {ir['age'][0]:.0f}-{ir['age'][1]:.0f}, {ir['service_proxy'][0]:.0f}-{ir['service_proxy'][1]:.0f} years since debut, {ir['prev_PA'][0]:.0f}-{ir['prev_PA'][1]:.0f} plate appearances.
- **Free agents often sign higher:** 2026 deals averaged about {D}3.1M above the expected salary in average yearly value (30 hitters).
- **Who is listed:** hitters with 250+ plate appearances in 2026, the same cutoff the models were trained on. Anyone with less, including injured stars, is not here.
- **Minimum-salary seasons** were left out of training and testing, so the estimates mean arbitration or free agent pay.
- **Not in the models:** injuries, defence, contract length, team budget.
- **Defence matters to pay:** on 2019-2026 salaries, strong fielders were paid about {premium:.0%} more, relative to the stats estimate, than weak ones.
""")
    with st.expander("Data notes"):
        st.markdown(f"""
- Dollars are 2026 dollars, indexed to the league average salary (the 2026 average is an estimate). Salary is season-start base pay.
- 2026 stats are from Baseball Savant (250+ plate appearances). Percentiles compare these hitters with the 2026 group.
- Fielding runs are Baseball Savant Fielding Run Value (strong: +5 or more, weak: -5 or worse). Shown as a note only; not a model input.
- Contract tags reflect signings listed as of 12/2/26; trades, releases and later signings are not tracked.
- Models were trained on 2000-2018 and are exactly the ones tested. Nothing is retrained in this app.
""")
