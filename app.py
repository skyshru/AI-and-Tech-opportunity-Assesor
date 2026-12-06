"""Enterprise Tech & AI Opportunity Assessment - Streamlit app."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.data import (COMPANIES, DIM_LABEL, DIMENSIONS, HEADROOM, LEVELS, RUBRIC,
                       SOURCES, USE_CASES)
from core.export import build_workbook
from core.model import (DEFAULT_GLOBALS, DEFAULT_WEIGHTS, SCENARIOS, UC_PARAMS,
                        default_params, evidence_confidence, feasibility, maturity_table,
                        overall_maturity, priority_table, roadmap, value_case, value_table)

st.set_page_config(page_title="Enterprise Tech & AI Opportunity Assessment",
                   page_icon="📊", layout="wide", initial_sidebar_state="expanded")

NAVY, BLUE, ORANGE, AQUA, MAGENTA = "#0b2545", "#2a78d6", "#eb6834", "#1baf7a", "#e87ba4"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
CO_COLOR = {"Capital One": BLUE, "JPMorgan Chase": ORANGE, "Ally Financial": AQUA, "Lloyds Banking Group": MAGENTA}
UC_COLOR = {"uc1": BLUE, "uc2": ORANGE, "uc3": AQUA, "uc4": MAGENTA, "uc5": "#6250d6"}

st.markdown(f"""
<style>
html, body, [class*="css"] {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }}
.block-container {{ padding-top: 1.2rem; max-width: 1280px; }}
[data-testid="stSidebar"] {{ background: {NAVY}; }}
[data-testid="stSidebar"] * {{ color: #e8eef7 !important; }}
[data-testid="stSidebar"] .stRadio label {{ padding: 4px 0; }}
[data-testid="stSidebar"] [data-baseweb="select"] * {{ color: {INK} !important; }}
.hero {{ background: linear-gradient(120deg, {NAVY} 0%, #14396b 100%); color: #fff; padding: 22px 28px;
        border-radius: 12px; margin-bottom: 18px; }}
.hero h1 {{ color:#fff; font-size: 1.55rem; margin: 0 0 4px 0; }}
.hero p {{ color:#cfe0f5; margin: 0; font-size: .95rem; }}
.kpi {{ background:#fff; border:1px solid {GRID}; border-radius:10px; padding:14px 16px; height:100%; }}
.kpi .l {{ color:{INK2}; font-size:.78rem; text-transform:uppercase; letter-spacing:.04em; }}
.kpi .v {{ color:{NAVY}; font-size:1.7rem; font-weight:700; line-height:1.25; }}
.kpi .s {{ color:{MUTED}; font-size:.82rem; }}
.help {{ background:#eef5fd; border-left:4px solid {BLUE}; padding:10px 14px; border-radius:6px;
        color:{INK2}; font-size:.92rem; margin-bottom:14px; }}
.rec {{ background:#fff; border:1px solid {GRID}; border-left:5px solid {BLUE}; border-radius:8px;
       padding:12px 16px; margin-bottom:10px; }}
.rec b {{ color:{NAVY}; }}
.pill {{ display:inline-block; padding:2px 10px; border-radius:99px; font-size:.78rem; font-weight:600; }}
.pill.high {{ background:#e1f4ea; color:#006300; }} .pill.med {{ background:#fff1d1; color:#7a5200; }}
.pill.low {{ background:#fde4e4; color:#9a1c1c; }}
.footer {{ color:{MUTED}; font-size:.78rem; border-top:1px solid {GRID}; margin-top:28px; padding-top:10px; }}
h2, h3 {{ color:{NAVY}; }}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ helpers
def kpi(label, value, sub=""):
    return f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>'


def help_box(text):
    st.markdown(f'<div class="help"><b>How to read this page.</b> {text}</div>', unsafe_allow_html=True)


def style_fig(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="#fff", plot_bgcolor="#fff",
                      font=dict(family="system-ui, Segoe UI, sans-serif", color=INK2, size=13),
                      legend=dict(orientation="h", y=-0.15))
    fig.update_xaxes(gridcolor=GRID, linecolor="#c3c2b7")
    fig.update_yaxes(gridcolor=GRID, linecolor="#c3c2b7")
    return fig


def money(m):
    """m in USD millions."""
    return f"-${abs(m):,.1f}M" if m < 0 else f"${m:,.1f}M"


def conf_pill(c):
    cls = {"High": "high", "Medium": "med", "Low": "low"}[c]
    return f'<span class="pill {cls}">{c} confidence</span>'


# ------------------------------------------------------------------ sidebar
st.sidebar.markdown("## 📊 Tech & AI Opportunity Assessment")
st.sidebar.caption("Where to invest first, what it is worth, and how to sequence it.")
company = st.sidebar.selectbox("Organisation", list(COMPANIES), help="Public companies, assessed from public sources only.")
scenario = st.sidebar.radio("Scenario", list(SCENARIOS), index=1, horizontal=True,
                            help="Conservative, Base or Optimistic assumptions for benefits and costs.")
PAGES = ["1  Executive summary", "2  Maturity diagnostic", "3  Use cases", "4  Value model",
         "5  Prioritisation", "6  Roadmap", "7  Evidence & method"]
page = st.sidebar.radio("Navigate", PAGES, label_visibility="collapsed")

# ------------------------------------------------------------------ state
g = dict(DEFAULT_GLOBALS)
params = default_params()
weights = dict(DEFAULT_WEIGHTS)

with st.sidebar.expander("Model settings", expanded=False):
    g["cost_per_hour"] = st.number_input("Loaded cost per hour ($)", 20.0, 200.0, g["cost_per_hour"], 5.0, key="g_cost")
    g["discount_rate"] = st.slider("Discount rate", 0.05, 0.20, g["discount_rate"], 0.01, key="g_disc")
    st.caption("Per-use-case drivers are on page 4. Priority weights are on page 5.")

E_default = COMPANIES[company]["employees"]
employees = st.sidebar.number_input("Employees in scope (approx.)", 1000, 500000, E_default, 500,
                                    key=f"emp_{company}", help="Rounded public headcount; edit to test a smaller scope.")

# Driver and weight widgets live on pages 4 and 5, but their values must apply on every page.
# Streamlit drops widget state when a widget is not rendered, so mirror values into a persistent store.
store = st.session_state.setdefault("store", {})
for key in list(st.session_state.keys()):
    if key.startswith(("p_", "w_")):
        store[key] = st.session_state[key]
for uc, ps in UC_PARAMS.items():
    for k in ps:
        params[uc][k] = store.get(f"p_{uc}_{k}", params[uc][k])
for k in weights:
    weights[k] = store.get(f"w_{k}", weights[k])

prio = priority_table(company, params, g, weights, scenario, employees=employees)
vtab = value_table(company, params, g, scenario, employees=employees)
scores = COMPANIES[company]["scores"]

st.sidebar.markdown("---")
xls = build_workbook(company, params, g, weights, scenario)
st.sidebar.download_button("⬇ Download Excel appendix", xls,
                           file_name=f"{company.replace(' ', '_')}_assessment_appendix.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

C = COMPANIES[company]
st.markdown(f'<div class="hero"><h1>{company}</h1><p>{C["segment"]} · {C["hq"]} · {C["ticker"]} · '
            f'Scenario: <b>{scenario}</b></p></div>', unsafe_allow_html=True)


# ================================================================== 1 EXEC SUMMARY
def page_summary():
    st.header("Executive summary")
    help_box("This is the answer in one page: how mature the organisation is, which AI and technology "
             "opportunities to do first, and what they are worth. Later pages show the working behind each number.")
    st.write(C["profile"])

    overall = overall_maturity(scores)
    top3 = prio.head(3)
    pos = top3[top3["NPV ($M)"] > 0]
    port = pos["NPV ($M)"].sum()
    weakest = min(scores, key=scores.get)

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(kpi("Overall maturity", f"{overall:.1f} / 5", LEVELS[min(5, round(overall))]), unsafe_allow_html=True)
    short = {"uc1": "Knowledge assistant", "uc2": "Agent assist", "uc3": "Doc extraction",
             "uc4": "Service-desk triage", "uc5": "Cloud cost"}
    c2.markdown(kpi("Top priority", short[top3.iloc[0]["uc"]],
                    f"{top3.iloc[0]['Use case']} · score {top3.iloc[0]['Priority score']:.0f} / 100"),
                unsafe_allow_html=True)
    c3.markdown(kpi("3-yr NPV, top picks", money(port), "Positive-NPV items among the top 3"), unsafe_allow_html=True)
    c4.markdown(kpi("Biggest capability gap", DIM_LABEL[weakest], f"Score {scores[weakest]:.1f} / 5"),
                unsafe_allow_html=True)

    st.subheader("Recommendation")
    wave = {0: "Start now", 1: "Start now", 2: "Next", 3: "Later", 4: "Later"}
    for i, r in prio.iterrows():
        v = vtab[vtab["uc"] == r["uc"]].iloc[0]
        pb = "no payback within 3 years" if pd.isna(v["Payback (months)"]) else f"payback ≈ {v['Payback (months)']:.0f} months"
        sig = COMPANIES[company]["signals"][r["uc"]][0]
        st.markdown(f'<div class="rec"><b>#{r["Rank"]}  {r["Use case"]}</b> - {wave[i]}<br>'
                    f'<span style="color:{INK2}">3-year NPV {money(r["NPV ($M)"])} · {pb} · '
                    f'feasibility {r["Feasibility score"]:.0f}/100 · public signal: {sig}</span></div>',
                    unsafe_allow_html=True)

    # robustness: does the winner change by scenario?
    st.subheader("How robust is the ranking?")
    rows = []
    for s in SCENARIOS:
        p = priority_table(company, params, g, weights, s, employees=employees)
        rows.append({"Scenario": s, "#1": p.iloc[0]["Use case"], "#2": p.iloc[1]["Use case"], "#3": p.iloc[2]["Use case"],
                     "Total NPV, all 5 ($M)": round(p["NPV ($M)"].sum(), 1)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    d = prio.sort_values("NPV ($M)")
    fig = go.Figure(go.Bar(x=d["NPV ($M)"], y=d["Use case"], orientation="h", marker_color=BLUE,
                           text=[money(x) for x in d["NPV ($M)"]], textposition="outside"))
    fig.update_layout(title="3-year NPV by use case ($M)", xaxis_title="NPV, $ millions", showlegend=False)
    st.plotly_chart(style_fig(fig, 340), use_container_width=True)

    st.markdown("#### What to keep in mind")
    st.markdown(
        "- Maturity scores are **outside-in judgements from public sources**, not insider knowledge. "
        "Dimensions with little public evidence are flagged *Low confidence*.\n"
        "- Dollar values come from a **transparent model with estimated drivers** (staff mix, volumes, time saved). "
        "They are not company-reported figures; change them on page 4.\n"
        "- The ranking is a **decision aid**: move the weights on page 5 to see how sensitive it is.")


# ================================================================== 2 DIAGNOSTIC
def page_diag():
    st.header("Maturity diagnostic")
    help_box("Each organisation is scored 1-5 on seven dimensions using a fixed rubric (1 = ad hoc, 5 = leading). "
             "Every score lists the public evidence behind it and how confident we are. Gaps (lower scores) show "
             "what could slow down AI adoption.")
    cmp = st.multiselect("Compare with", [c for c in COMPANIES if c != company], default=[])
    labels = [d[1] for d in DIMENSIONS]
    fig = go.Figure()
    for name in [company] + cmp:
        s = COMPANIES[name]["scores"]
        vals = [s[d[0]] for d in DIMENSIONS]
        fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=labels + labels[:1], name=name, fill="toself",
                                      opacity=.55, line=dict(color=CO_COLOR[name], width=2)))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 5], tickvals=[1, 2, 3, 4, 5], gridcolor=GRID)))

    left, right = st.columns([1, 1])
    with left:
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)
    with right:
        mat = pd.DataFrame({n: COMPANIES[n]["scores"] for n in COMPANIES}).rename(index=DIM_LABEL)
        hm = go.Figure(go.Heatmap(z=mat.values, x=list(mat.columns), y=list(mat.index), zmin=1, zmax=5,
                                  colorscale=[[0, "#cde2fb"], [.5, "#3987e5"], [1, "#0d366b"]],
                                  text=[[f"{v:.1f}" for v in r] for r in mat.values], texttemplate="%{text}",
                                  textfont=dict(size=13), colorbar=dict(title="Score")))
        hm.update_layout(title="All organisations at a glance", yaxis=dict(autorange="reversed"))
        st.plotly_chart(style_fig(hm, 420), use_container_width=True)

    st.subheader(f"{company}: score by dimension")
    for key, label in DIMENSIONS:
        s = scores[key]
        conf = evidence_confidence(company, key)
        with st.expander(f"{label}  -  {s:.1f} / 5  ({LEVELS[min(5, round(s))]})", expanded=False):
            st.markdown(conf_pill(conf) + f"  &nbsp; {C['rationale'][key]}", unsafe_allow_html=True)
            ev = C["evidence"][key]
            if ev:
                st.markdown("**Public evidence**")
                for text, sids in ev:
                    links = ", ".join(f"[{sid}]({SOURCES[sid][1]})" for sid in sids)
                    st.markdown(f"- {text}  *({links})*")
            else:
                st.markdown("*No direct public datapoint reviewed. Score is inferred from adjacent signals, so treat it as indicative.*")
            st.markdown("**Rubric** (what each level means)")
            for lvl, desc in enumerate(RUBRIC[key], 1):
                mark = "**→**" if lvl == round(s) else "&nbsp;&nbsp;"
                st.markdown(f"{mark} **{lvl} {LEVELS[lvl]}**: {desc}", unsafe_allow_html=True)


# ================================================================== 3 USE CASES
def page_uc():
    st.header("Use-case inventory")
    help_box("Five candidate opportunities. For each: the value it targets, the main risks, who would own it, "
             "whether the organisation has already shown public signs of doing it, and how well its current "
             "foundations fit what the use case needs (feasibility).")
    summary = []
    for uc, u in USE_CASES.items():
        status, note, sids = C["signals"][uc]
        summary.append({"Use case": u["name"], "Public signal": status,
                        "Feasibility (0-100)": round(feasibility(company, uc, scores)),
                        "Inherent risk (1-5)": u["inherent_risk"], "Months to first value": u["months_to_value"]})
    st.dataframe(pd.DataFrame(summary), hide_index=True, use_container_width=True,
                 column_config={"Feasibility (0-100)": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d")})

    for uc, u in USE_CASES.items():
        status, note, sids = C["signals"][uc]
        with st.expander(f"{u['name']}", expanded=False):
            a, b = st.columns(2)
            a.markdown(f"**Value lever**  \n{u['lever']}")
            a.markdown(f"**Key risks / feasibility questions**  \n{u['risks']}")
            a.markdown(f"**Suggested owner**  \n{u['owner']}")
            b.markdown(f"**Success measures**  \n{u['kpis']}")
            b.markdown(f"**Needs first**  \n{u['depends']}")
            links = ", ".join(f"[{s}]({SOURCES[s][1]})" for s in sids)
            b.markdown(f"**Public signal at {company}: {status}**  \n{note} {('(' + links + ')') if links else ''}")
            fit = u["fit"]
            contrib = pd.DataFrame({"Dimension": [DIM_LABEL[d] for d in fit], "Weight in fit": list(fit.values()),
                                    "Company score": [scores[d] for d in fit]})
            contrib["Contribution (pts)"] = contrib["Weight in fit"] * contrib["Company score"] / 5 * 100
            fig = px.bar(contrib.sort_values("Contribution (pts)"), x="Contribution (pts)", y="Dimension",
                         orientation="h", color_discrete_sequence=[UC_COLOR[uc]],
                         title=f"Why feasibility is {feasibility(company, uc, scores):.0f}/100")
            st.plotly_chart(style_fig(fig, 280), use_container_width=True, key=f"fit_{uc}")


# ================================================================== 4 VALUE
def page_value():
    st.header("Value model")
    help_box("A simple three-year business case per use case: benefit (time or cost saved) minus cost (build, "
             "integration and running). Open a use case below and move its sliders; everything recalculates. "
             "NPV is the 3-year value in today's dollars. Payback is how long until cumulative cash turns positive.")

    st.subheader("Drivers (editable)")
    st.caption("These are modelled estimates, not company-reported figures. Defaults are deliberately conservative.")
    for uc, ps in UC_PARAMS.items():
        with st.expander(USE_CASES[uc]["name"]):
            cols = st.columns(2)
            for i, (k, spec) in enumerate(ps.items()):
                label, default, lo, hi, step, hlp = spec
                key = f"p_{uc}_{k}"
                t = type(default)
                cols[i % 2].slider(label, min_value=t(lo), max_value=t(hi), value=t(store.get(key, default)),
                                   step=t(step), help=hlp or None, key=key)

    st.subheader(f"Results: {scenario} scenario")
    show = vtab.drop(columns=["uc"]).copy()
    show["ROI"] = show["ROI"] * 100
    st.dataframe(show, hide_index=True, use_container_width=True, column_config={
        "3-yr benefit ($M)": st.column_config.NumberColumn(format="%.1f"),
        "3-yr cost ($M)": st.column_config.NumberColumn(format="%.1f"),
        "NPV ($M)": st.column_config.NumberColumn(format="%.1f"),
        "ROI": st.column_config.NumberColumn(format="%.0f%%", help="(Benefit - cost) / cost over 3 years"),
        "Payback (months)": st.column_config.NumberColumn(format="%.0f"),
        "Feasibility": st.column_config.NumberColumn(format="%.0f")})

    t1, t2, t3 = st.tabs(["Benefit vs cost", "Cash flow by year", "Scenarios"])
    with t1:
        fig = go.Figure()
        fig.add_bar(x=vtab["Use case"], y=vtab["3-yr benefit ($M)"], name="3-yr benefit", marker_color=BLUE)
        fig.add_bar(x=vtab["Use case"], y=vtab["3-yr cost ($M)"], name="3-yr cost", marker_color=ORANGE)
        fig.update_layout(barmode="group", yaxis_title="$ millions")
        st.plotly_chart(style_fig(fig), use_container_width=True)
    with t2:
        by_name = {u["name"]: k for k, u in USE_CASES.items()}
        pick = by_name[st.selectbox("Use case", list(by_name))]
        v = value_case(company, pick, params, g, scenario, employees=employees)
        fig = go.Figure()
        fig.add_bar(x=["Year 0", "Year 1", "Year 2", "Year 3"], y=[x / 1e6 for x in v["cash"]], name="Net cash flow",
                    marker_color=[BLUE if x >= 0 else ORANGE for x in v["cash"]])
        fig.add_scatter(x=["Year 0", "Year 1", "Year 2", "Year 3"], y=[x / 1e6 for x in v["cumulative"]],
                        name="Cumulative", mode="lines+markers", line=dict(color=NAVY, width=2))
        fig.update_layout(yaxis_title="$ millions")
        st.plotly_chart(style_fig(fig), use_container_width=True)
        st.caption(f"Readiness factor {v['realization']:.0%} (stronger foundations capture more of the potential) · "
                   f"remaining headroom {v['headroom']:.0%} (lower where the organisation already shows the capability).")
    with t3:
        rows = []
        for uc in USE_CASES:
            r = {"Use case": USE_CASES[uc]["name"]}
            for s in SCENARIOS:
                r[f"{s} NPV ($M)"] = round(value_case(company, uc, params, g, s, employees=employees)["npv"] / 1e6, 1)
            rows.append(r)
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        st.caption("Conservative = benefits ×0.6, costs ×1.25. Optimistic = benefits ×1.3, costs ×0.9.")


# ================================================================== 5 PRIORITY
def page_prio():
    st.header("Prioritisation")
    help_box("Each use case gets four scores out of 100 and a weighted total. **Value** = NPV relative to the best option; "
             "**Feasibility** = how well current foundations fit; **Risk** = safer scores higher (reduced where governance is "
             "strong); **Speed** = faster time to first value scores higher. Change the weights to see if the ranking holds.")
    cols = st.columns(4)
    for col, k in zip(cols, weights):
        col.slider(f"{k} weight", 0, 100, int(store.get(f"w_{k}", DEFAULT_WEIGHTS[k])), 5, key=f"w_{k}")
    st.caption("Weights are normalised, so only their proportions matter.")

    show = prio[["Rank", "Use case", "Priority score", "Value score", "Feasibility score", "Risk score", "Speed score", "NPV ($M)"]]
    pc = lambda: st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f")
    st.dataframe(show, hide_index=True, use_container_width=True, column_config={
        "Priority score": pc(), "Value score": pc(), "Feasibility score": pc(), "Risk score": pc(),
        "Speed score": pc(), "NPV ($M)": st.column_config.NumberColumn(format="%.1f")})

    a, b = st.columns(2)
    with a:
        fig = go.Figure()
        for _, r in prio.iterrows():
            fig.add_trace(go.Scatter(x=[r["Feasibility score"]], y=[r["Value score"]], mode="markers+text",
                                     marker=dict(size=max(14, r["Priority score"] * .5), color=UC_COLOR[r["uc"]],
                                                 line=dict(width=2, color="#fff")),
                                     text=[f"#{r['Rank']}"], textposition="middle center",
                                     textfont=dict(color="#fff", size=12), name=r["Use case"]))
        fig.update_layout(title="Value vs feasibility (bubble size = priority score)",
                          xaxis_title="Feasibility (0-100)", yaxis_title="Value (0-100)")
        fig.update_xaxes(range=[0, 105])
        fig.update_yaxes(range=[-8, 108])
        fig.add_vline(x=65, line_dash="dot", line_color=MUTED)
        fig.add_hline(y=50, line_dash="dot", line_color=MUTED)
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)
    with b:
        w = pd.Series(weights) / sum(weights.values())
        contrib = pd.DataFrame({
            "Use case": prio["Use case"],
            "Value": prio["Value score"] * w["Value"], "Feasibility": prio["Feasibility score"] * w["Feasibility"],
            "Risk": prio["Risk score"] * w["Risk"], "Speed": prio["Speed score"] * w["Speed"]})
        fig = go.Figure()
        for name, col in zip(["Value", "Feasibility", "Risk", "Speed"], [BLUE, ORANGE, AQUA, MAGENTA]):
            fig.add_bar(y=contrib["Use case"], x=contrib[name], name=name, orientation="h", marker_color=col)
        fig.update_layout(barmode="stack", title="What drives each score", xaxis_title="Points",
                          yaxis=dict(autorange="reversed"))
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)

    top = prio.iloc[0]
    parts = {k: top[f"{k} score"] * w[k] for k in weights}
    lead = max(parts, key=parts.get)
    st.markdown(f"**Why #1 is {top['Use case']}:** it scores {top['Priority score']:.0f}/100, with most points coming "
                f"from **{lead}** ({parts[lead]:.0f} pts). Its NPV is {money(top['NPV ($M)'])} and it needs about "
                f"{top['Months to first value']} months to first value.")


# ================================================================== 6 ROADMAP
def page_road():
    st.header("Roadmap")
    help_box("A sequenced plan built from the ranking: foundations first where the diagnostic shows gaps, then use cases "
             "in waves by priority. Start dates are indicative and assume a January 2027 kick-off.")
    rm = roadmap(company, prio)
    fig = px.timeline(rm, x_start="Start", x_end="Finish", y="Workstream", color="Type",
                      color_discrete_map={"Enabler": ORANGE, "Use case": BLUE}, hover_data=["Owner", "Phase"])
    fig.update_yaxes(autorange="reversed", title="")
    fig.update_layout(legend_title_text="")
    st.plotly_chart(style_fig(fig, 80 + 52 * len(rm)), use_container_width=True)

    if (rm["Type"] == "Enabler").sum() == 0:
        st.success("No dimension scores below 3.5, so no separate foundation workstreams are required.")
    for phase, grp in rm.groupby("Phase", sort=False):
        st.subheader(phase)
        st.dataframe(grp[["Workstream", "Owner", "Start month", "Duration (months)", "Depends on", "Key risk", "Success measure"]],
                     hide_index=True, use_container_width=True)


# ================================================================== 7 EVIDENCE
def page_method():
    st.header("Evidence & method")
    help_box("Everything here is auditable: the sources behind the scores, how each number is computed, and what the "
             "analysis cannot tell you.")
    t1, t2, t3 = st.tabs(["Sources", "How it works", "Limits & disclosure"])
    with t1:
        df = pd.DataFrame([{"ID": k, "Source": v[0], "Type": v[2], "Link": v[1]} for k, v in SOURCES.items()])
        st.dataframe(df, hide_index=True, use_container_width=True,
                     column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")})
        st.caption("Vendor case studies and press coverage are secondary sources and can be promotional. "
                   "Where possible, the 10-K or annual report should be read directly.")
    with t2:
        st.markdown("""
**1. Maturity scoring.** Seven dimensions scored 1-5 against a written rubric. The score is an analyst judgement;
confidence is *High* with 2+ public datapoints, *Medium* with 1, *Low* with none.

**2. Feasibility (0-100).** Each use case needs a different mix of capabilities. Feasibility is the weighted average of the
organisation's dimension scores using that mix, scaled to 100.

**3. Value model (3 years).**
- Steady-state benefit = volume × effort saved × cost per hour × value-capture rate (cloud: spend × savings × share actioned).
- Benefit is multiplied by **headroom** (lower where the organisation already shows the capability: 50% live at scale, 70% live/pilot, 90% adjacent, 100% none)
  and a **readiness factor** (50% + 50% × feasibility).
- Benefits ramp 40% / 80% / 100% over years 1-3. Cost = build (scales with the square root of headcount) + 25% integration, plus running cost.
- NPV discounts yearly cash flow; ROI = (benefit - cost) / cost; payback interpolates when cumulative cash turns positive.

**4. Priority score.** Weighted average of Value (NPV relative to best), Feasibility, Risk (inherent risk, reduced by up to 0.5 per
governance point above 3) and Speed (months to first value). Weights are user-adjustable.

**5. Roadmap.** Foundations for dimensions below 3.5 (max 3), then use cases in waves by rank.
""")
    with t3:
        st.markdown("""
- This is an **independent portfolio case study** using public information about publicly listed companies. The organisations have not reviewed or endorsed it.
- Maturity scores are **outside-in estimates**. They do not reflect internal data, systems or documents.
- Headcount is rounded; operating volumes (tickets, documents, cloud spend, contact-centre staff) are **modelled estimates**, not company-reported.
- Time savings are not all cashable; the *value capture* driver reflects this and should be validated in a pilot.
- No predictive accuracy is claimed. Results show **relative ordering and order of magnitude** under stated assumptions.
- Not a proprietary diagnostic of any consulting firm.
""")


PAGE_FN = {PAGES[0]: page_summary, PAGES[1]: page_diag, PAGES[2]: page_uc, PAGES[3]: page_value,
           PAGES[4]: page_prio, PAGES[5]: page_road, PAGES[6]: page_method}
PAGE_FN[page]()

st.markdown('<div class="footer">Independent analysis based on public sources. Scores are analyst judgements and '
            'financial figures are modelled estimates. Not affiliated with or endorsed by the organisations shown.</div>',
            unsafe_allow_html=True)
