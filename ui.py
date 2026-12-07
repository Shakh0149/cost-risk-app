"""
ui.py - colours, cards and charts for the app.

Kept separate from app.py so the task logic stays easy to read. Colours:
  * blue  = Historical benchmark, orange = Random forest, aqua = Logistic
    regression. Each approach keeps its colour everywhere, and is always
    named in text too, so colour never carries meaning on its own.
  * green / red / amber = caught / missed / false alert, always shown with an
    icon and a word.
The palette was checked for colour-blind separation (blue vs orange).
"""
import html

import altair as alt
import pandas as pd
import streamlit as st

BENCH, RF, LR = "#257de0", "#f47230", "#00b894"
APPROACH_COLOURS = {"Historical benchmark": BENCH, "Random forest": RF,
                    "Logistic regression": LR}
GOOD, CRITICAL, WARNING = "#0aac23", "#dc3c3d", "#fbb315"
INK, INK_2, GRID, TRACK = "#191919", "#666666", "#e7e7e7", "#eef1f5"
NAVY = "#0e3d7e"

CSS = f"""
<style>
.cr-hero {{background: linear-gradient(135deg, {NAVY} 0%, #1b64be 70%, #338ced 100%);
  color: #fff; border-radius: 16px; padding: 22px 22px 18px; margin: 4px 0 14px;}}
.cr-hero h1 {{color:#fff; font-size: 1.9rem; margin: 0 0 4px; padding: 0;}}
.cr-hero p {{color: #e6efff; margin: 0; font-size: .95rem;}}
.cr-road {{height: 6px; margin-top: 14px; border-radius: 3px;
  background: repeating-linear-gradient(90deg, #ffd34d 0 22px, transparent 22px 36px);}}
.cr-steps {{display:flex; gap:6px; margin: 4px 0 10px; flex-wrap: wrap;}}
.cr-step {{flex:1; min-width: 90px; text-align:center; font-size:.8rem; padding:6px 4px;
  border-radius: 999px; background:{TRACK}; color:{INK_2}; font-weight:600;}}
.cr-step.on {{background:{NAVY}; color:#fff;}}
.cr-step.done {{background:#d7f5dc; color:#006c10;}}
.cr-key {{display:flex; gap:10px; flex-wrap:wrap; margin:6px 0 4px;}}
.cr-chip {{display:flex; align-items:center; gap:8px; background:#fff; border:1px solid rgba(11,11,11,.1);
  border-radius: 12px; padding: 8px 10px; flex:1; min-width: 220px; font-size:.86rem; color:{INK};}}
.cr-dot {{width:12px; height:12px; border-radius:50%; flex: none;}}
.cr-tiles {{display:grid; grid-template-columns: 1fr 1fr 1fr; gap:6px; margin: 2px 0 10px;}}
.cr-tile {{background:#fff; border:1px solid rgba(11,11,11,.1); border-radius:10px;
  padding:8px 10px; border-top: 4px solid var(--c);}}
.cr-tile .n {{font-size:1.5rem; font-weight:700; color:{INK}; line-height:1.1;}}
.cr-tile .l {{font-size:.75rem; color:{INK_2};}}
.cr-appr {{font-size:.85rem; font-weight:700; color:{INK}; margin: 8px 0 4px;
  display:flex; align-items:center; gap:6px;}}
.cr-card-head {{display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;}}
.cr-label {{font-weight:800; font-size:1.05rem; color:{INK};}}
.cr-pill {{font-size:.75rem; padding:3px 9px; border-radius:999px; background:{TRACK}; color:{INK};}}
.cr-alert {{font-size:.75rem; padding:3px 9px; border-radius:999px; background:#fff4d6;
  color:#7a5200; font-weight:700; border:1px solid {WARNING};}}
.cr-bar {{margin: 8px 0 2px;}}
.cr-bar .top {{display:flex; justify-content:space-between; font-size:.82rem; color:{INK};}}
.cr-track {{position:relative; height:12px; background:{TRACK}; border-radius:6px; margin-top:3px;}}
.cr-fill {{position:absolute; left:0; top:0; bottom:0; border-radius:6px;}}
.cr-th {{position:absolute; top:-3px; bottom:-3px; width:2px; background:{INK};}}
.cr-note {{font-size:.75rem; color:{INK_2}; margin-top:4px;}}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="cr-hero"><h1>🛣️ {html.escape(title)}</h1>'
                f'<p>{html.escape(subtitle)}</p><div class="cr-road"></div></div>',
                unsafe_allow_html=True)


def steps(current):
    """Step tracker: 1 Threshold, 2 Review, 3 Submit."""
    names = ["1 · Threshold", "2 · Review", "3 · Submit"]
    out = []
    for i, n in enumerate(names, 1):
        cls = "on" if i == current else ("done" if i < current else "")
        out.append(f'<div class="cr-step {cls}">{n}</div>')
    st.markdown(f'<div class="cr-steps">{"".join(out)}</div>', unsafe_allow_html=True)


def approach_key():
    st.markdown(
        f'<div class="cr-key">'
        f'<div class="cr-chip"><span class="cr-dot" style="background:{BENCH}"></span>'
        f'<span><b>Historical benchmark</b>: share of past contracts of the same scheme type '
        f'and value band that overran.</span></div>'
        f'<div class="cr-chip"><span class="cr-dot" style="background:{RF}"></span>'
        f'<span><b>Random forest</b>: machine-learning model combining all the award-stage '
        f'details.</span></div></div>', unsafe_allow_html=True)


def outcome_tiles(name, colour, counts):
    """Caught / missed / false alerts for one approach, as three tiles."""
    tiles = [("✅ Caught", counts["caught"], GOOD), ("❌ Missed", counts["missed"], CRITICAL),
             ("⚠️ False alerts", counts["false_alerts"], WARNING)]
    body = "".join(f'<div class="cr-tile" style="--c:{c}"><div class="n">{n}</div>'
                   f'<div class="l">{lab}</div></div>' for lab, n, c in tiles)
    st.markdown(f'<div class="cr-appr"><span class="cr-dot" style="background:{colour}"></span>'
                f'{html.escape(name)}</div><div class="cr-tiles">{body}</div>',
                unsafe_allow_html=True)


def risk_bar(name, colour, risk, threshold):
    """One risk estimate as a coloured bar, with the threshold marked."""
    alert = ' <b style="color:#7a5200">⚠️ above threshold</b>' if risk >= threshold else ""
    return (f'<div class="cr-bar"><div class="top"><span>'
            f'<span class="cr-dot" style="background:{colour};display:inline-block;'
            f'width:9px;height:9px;margin-right:5px"></span>{html.escape(name)}{alert}</span>'
            f'<b>{risk:.0%}</b></div><div class="cr-track">'
            f'<div class="cr-fill" style="width:{risk * 100:.1f}%;background:{colour}"></div>'
            f'<div class="cr-th" style="left:calc({threshold * 100:.1f}% - 1px)"></div>'
            f'</div></div>')


def contract_card_html(label, scheme, budget, bench, rf, threshold):
    any_alert = bench >= threshold or rf >= threshold
    badge = '<span class="cr-alert">⚠️ Alert</span>' if any_alert else ""
    return (f'<div class="cr-card-head"><span class="cr-label">{html.escape(label)}</span>'
            f'<span style="display:flex;gap:6px;flex-wrap:wrap">'
            f'<span class="cr-pill">{html.escape(scheme)}</span>'
            f'<span class="cr-pill">£{budget:.1f}m</span>{badge}</span></div>'
            + risk_bar("Historical benchmark", BENCH, bench, threshold)
            + risk_bar("Random forest", RF, rf, threshold)
            + f'<div class="cr-note">Black line = your alert threshold ({threshold:.0%}).</div>')


# ------------------------------------------------------------------ charts
def _base(chart, height):
    return (chart.properties(height=height)
            .configure_axis(labelColor=INK_2, titleColor=INK_2, gridColor=GRID,
                            domainColor="#c2c2c2", labelFontSize=12, titleFontSize=12)
            .configure_legend(labelColor=INK_2, titleColor=INK_2, orient="top", labelFontSize=12)
            .configure_view(stroke=None))


def _colour(domain):
    return alt.Scale(domain=domain, range=[APPROACH_COLOURS[d] for d in domain])


def auc_interval_chart(rows):
    """AUC with 95% interval per approach: dot + whisker, 0.5 = guessing."""
    df = pd.DataFrame(rows)
    dom = list(df["approach"])
    y = alt.Y("approach:N", title=None, sort=dom, axis=alt.Axis(labelLimit=200))
    xs = alt.Scale(domain=[0.4, 1.0])
    rule = alt.Chart(df).mark_rule(strokeWidth=3, strokeCap="round").encode(
        x=alt.X("lo:Q", title="AUC (0.5 = guessing, 1 = perfect)",
                scale=alt.Scale(domain=[0.4, 1.0])), x2="hi:Q", y=y,
        color=alt.Color("approach:N", scale=_colour(dom), legend=None))
    dot = alt.Chart(df).mark_circle(size=160, stroke="#fff", strokeWidth=2, opacity=1).encode(
        x=alt.X("auc:Q", scale=xs), y=y,
        color=alt.Color("approach:N", scale=_colour(dom), legend=None),
        tooltip=[alt.Tooltip("approach:N", title="Approach"),
                 alt.Tooltip("auc:Q", format=".3f", title="AUC"),
                 alt.Tooltip("lo:Q", format=".3f", title="95% CI low"),
                 alt.Tooltip("hi:Q", format=".3f", title="95% CI high")])
    text = alt.Chart(df).mark_text(dy=-16, color=INK, fontSize=12).encode(
        x=alt.X("auc:Q", scale=xs), y=y, text=alt.Text("auc:Q", format=".2f"))
    guess = alt.Chart(pd.DataFrame({"x": [0.5]})).mark_rule(
        strokeDash=[4, 4], color="#c2c2c2").encode(x=alt.X("x:Q", scale=xs))
    return _base(guess + rule + dot + text, 60 * len(df) + 40)


def matched_rate_chart(rows):
    """Caught / missed / false alerts at the matched false-alert rate."""
    df = pd.DataFrame(rows).melt("approach", var_name="outcome", value_name="contracts")
    dom = list(dict.fromkeys(df["approach"]))
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=4, height=16).encode(
        y=alt.Y("approach:N", title=None, sort=dom, axis=None),
        x=alt.X("contracts:Q", title="Contracts"),
        row=alt.Row("outcome:N", title=None, sort=["Caught", "Missed", "False alerts"],
                    header=alt.Header(labelColor=INK, labelFontWeight="bold", labelAngle=0,
                                      labelAlign="left", labelAnchor="start")),
        color=alt.Color("approach:N", scale=_colour(dom), title=None),
        tooltip=["approach", "outcome", "contracts"])
    return (bars.properties(height=44)
            .configure_axis(labelColor=INK_2, titleColor=INK_2, gridColor=GRID)
            .configure_legend(orient="top", labelColor=INK_2)
            .configure_view(stroke=None))


def calibration_chart(cal):
    """Predicted risk vs actual overrun rate; on the dashed line = well calibrated."""
    cal = cal.assign(approach=cal["approach"].map(
        {"benchmark": "Historical benchmark", "random_forest": "Random forest"}))
    dom = ["Historical benchmark", "Random forest"]
    diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        strokeDash=[4, 4], color="#c2c2c2").encode(x="x:Q", y="y:Q")
    enc = dict(x=alt.X("mean_predicted:Q", title="Average predicted risk",
                       axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
               y=alt.Y("actual_overrun_rate:Q", title="Actual overrun rate",
                       axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
               color=alt.Color("approach:N", scale=_colour(dom), title=None))
    line = alt.Chart(cal).mark_line(strokeWidth=2).encode(**enc)
    pts = alt.Chart(cal).mark_circle(size=90, stroke="#fff", strokeWidth=2, opacity=1).encode(
        **enc, tooltip=[alt.Tooltip("approach:N", title="Approach"),
                        alt.Tooltip("band:N", title="Risk band"),
                        alt.Tooltip("contracts:Q", title="Contracts"),
                        alt.Tooltip("mean_predicted:Q", format=".0%", title="Predicted"),
                        alt.Tooltip("actual_overrun_rate:Q", format=".0%", title="Actual")])
    return _base(diag + line + pts, 300)


def sensitivity_chart(sens):
    """AUC of each approach in each scenario (dot plot)."""
    sens = sens.dropna(subset=["auc"])
    dom = [a for a in APPROACH_COLOURS if a in set(sens["approach"])]
    order = list(dict.fromkeys(sens["scenario"]))
    pts = alt.Chart(sens).mark_point(size=110, filled=True, opacity=1, stroke="#fff",
                                     strokeWidth=1.5).encode(
        y=alt.Y("scenario:N", title=None, sort=order, axis=alt.Axis(labelLimit=260)),
        x=alt.X("auc:Q", title="AUC on later contracts", scale=alt.Scale(zero=False)),
        color=alt.Color("approach:N", scale=_colour(dom), title=None),
        shape=alt.Shape("approach:N", scale=alt.Scale(domain=dom,
                        range=["circle", "square", "triangle-up"]), title=None),
        tooltip=["scenario", "approach", alt.Tooltip("auc:Q", format=".3f"),
                 "caught", "missed", "false_alerts"])
    return _base(pts, 40 * len(order) + 30)


FIELD_NAMES = {"scheme_type": "Scheme type", "design_stage_at_award": "Design stage at award",
               "ground_risk_rating": "Ground risk", "region": "Region",
               "utilities_diversions": "Utilities diversions",
               "procurement_route": "Procurement route",
               "planned_duration_months": "Planned duration", "award_budget_gbp_m": "Award budget",
               "value_band": "Value band"}


def importance_chart(imp):
    imp = imp.sort_values("auc_drop_mean", ascending=False)
    imp = imp.assign(field=imp["field"].map(lambda f: FIELD_NAMES.get(f, f)))
    bars = alt.Chart(imp).mark_bar(color=RF, cornerRadiusEnd=4, height=14).encode(
        y=alt.Y("field:N", title=None, sort=list(imp["field"]), axis=alt.Axis(labelLimit=220)),
        x=alt.X("auc_drop_mean:Q", title="Drop in AUC when the field is shuffled"),
        tooltip=[alt.Tooltip("field:N", title="Field"),
                 alt.Tooltip("auc_drop_mean:Q", format=".3f", title="Mean drop"),
                 alt.Tooltip("auc_drop_sd:Q", format=".3f", title="SD")])
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#c2c2c2").encode(x="x:Q")
    return _base(zero + bars, 26 * len(imp) + 30)


def flag_count_chart(log):
    counts = (pd.Series([lab for s in log["flagged_labels"].dropna() for lab in str(s).split(";")])
              .value_counts().rename_axis("contract").reset_index(name="times flagged"))
    bars = alt.Chart(counts).mark_bar(color=NAVY, cornerRadiusEnd=4, height=14).encode(
        y=alt.Y("contract:N", title=None, sort="-x", axis=alt.Axis(labelOverlap=False)),
        x=alt.X("times flagged:Q", title="Times flagged by participants"),
        tooltip=["contract", "times flagged"])
    return _base(bars, 30 * len(counts) + 30)
