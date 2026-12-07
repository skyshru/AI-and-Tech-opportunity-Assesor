"""TechValue Lens - independent technology decision-support application (Streamlit)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.assumptions import (COST_PER_HOUR_SPEC, HEADROOM_BASIS, SCENARIOS, USE_CASE_ASSUMPTIONS)
from core.data import (COMPANIES, DIM_KEYS, DIM_LABEL, KIND_LABEL, LEVELS, NOT_ASSESSED, RUBRIC, SOURCES, USE_CASES)
from core.export import build_workbook
from core.model import (BASES, BUILD_REFERENCE_EMPLOYEES, DEFAULT_WEIGHTS, Config, assumption_register, confidence_for,
                        feasibility_detail, headroom_prior, key_driver, maturity_summary, maturity_table, priority,
                        rank_under_weightings, roadmap, scores_for, sensitivity, value_case, value_table)

PRODUCT = "TechValue Lens"
TAGLINE = "Understanding the value behind technology investments."
DISCLAIMER = ("TechValue Lens is an independent portfolio case study that uses public information. The organisations shown have not "
              "reviewed or endorsed it. Maturity levels are analyst judgements and financial figures are modelled estimates, "
              "not company-reported results or predictions.")

st.set_page_config(page_title=f"{PRODUCT} | {TAGLINE}", page_icon="🔍", layout="wide", initial_sidebar_state="expanded")

NAVY, BLUE, ORANGE, AQUA, MAGENTA, VIOLET = "#0b2545", "#2a78d6", "#eb6834", "#1baf7a", "#e87ba4", "#6250d6"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
UC_COLOR = {"uc1": BLUE, "uc2": ORANGE, "uc3": AQUA, "uc4": MAGENTA, "uc5": VIOLET}

st.markdown(f"""
<style>
html, body, [class*="css"] {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }}
.block-container {{ padding-top: 1.2rem; max-width: 1280px; }}
[data-testid="stSidebar"] {{ background: {NAVY}; }}
[data-testid="stSidebar"] * {{ color: #e8eef7 !important; }}
[data-testid="stSidebar"] [data-baseweb="select"] * {{ color: {INK} !important; }}
[data-testid="stSidebar"] input {{ color: {INK} !important; }}
.hero {{ background: linear-gradient(120deg, {NAVY} 0%, #14396b 100%); color: #fff; padding: 22px 28px; border-radius: 12px; margin-bottom: 14px; }}
.hero h1 {{ color:#fff; font-size: 1.55rem; margin: 0 0 4px 0; }}
.hero p {{ color:#cfe0f5; margin: 0; font-size: .95rem; }}
.kpi {{ background:#fff; border:1px solid {GRID}; border-radius:10px; padding:14px 16px; height:100%; }}
.kpi .l {{ color:{INK2}; font-size:.78rem; text-transform:uppercase; letter-spacing:.04em; }}
.kpi .v {{ color:{NAVY}; font-size:1.6rem; font-weight:700; line-height:1.25; }}
.kpi .s {{ color:{MUTED}; font-size:.82rem; }}
.help {{ background:#eef5fd; border-left:4px solid {BLUE}; padding:10px 14px; border-radius:6px; color:{INK2}; font-size:.92rem; margin-bottom:14px; }}
.warn {{ background:#fff7e6; border-left:4px solid #eda100; padding:10px 14px; border-radius:6px; color:#5a4100; font-size:.92rem; margin-bottom:14px; }}
.rec {{ background:#fff; border:1px solid {GRID}; border-left:5px solid {BLUE}; border-radius:8px; padding:12px 16px; margin-bottom:10px; }}
.rec.neg {{ border-left-color:{ORANGE}; }}
.rec b {{ color:{NAVY}; }}
.pill {{ display:inline-block; padding:2px 10px; border-radius:99px; font-size:.78rem; font-weight:600; }}
.pill.high {{ background:#e1f4ea; color:#006300; }} .pill.med {{ background:#fff1d1; color:#7a5200; }}
.pill.low {{ background:#fde4e4; color:#9a1c1c; }} .pill.na {{ background:#ececec; color:#444; }}
.footer {{ color:{MUTED}; font-size:.78rem; border-top:1px solid {GRID}; margin-top:28px; padding-top:10px; }}
h2, h3 {{ color:{NAVY}; }}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ helpers
def kpi(label, value, sub=""):
    return f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>'


def help_box(text):
    st.markdown(f'<div class="help"><b>How to read this page.</b> {text}</div>', unsafe_allow_html=True)


def warn_box(text):
    st.markdown(f'<div class="warn">{text}</div>', unsafe_allow_html=True)


def style_fig(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="#fff", plot_bgcolor="#fff",
                      font=dict(family="system-ui, Segoe UI, sans-serif", color=INK2, size=13), legend=dict(orientation="h", y=-0.18))
    fig.update_xaxes(gridcolor=GRID, linecolor="#c3c2b7")
    fig.update_yaxes(gridcolor=GRID, linecolor="#c3c2b7")
    return fig


def money(m):
    """m in USD millions."""
    return f"-${abs(m):,.1f}M" if m < 0 else f"${m:,.1f}M"


def pill(label):
    cls = {"High": "high", "Medium": "med", "Low": "low"}.get(label, "na")
    text = NOT_ASSESSED if label == "Not assessed" else f"{label} confidence"
    return f'<span class="pill {cls}">{text}</span>'


def src_links(sids):
    return ", ".join(f"[{s}]({SOURCES[s]['url']})" for s in sids)


def pay(v):
    return "not within 3 years" if v is None or pd.isna(v) else f"{v:.0f} months"


def npv_flag(x):
    return "▼ Negative NPV" if x <= 0 else "▲ Positive NPV"


# ------------------------------------------------------------------ sidebar
st.sidebar.markdown(f"## 🔍 {PRODUCT}")
st.sidebar.caption(TAGLINE)
company = st.sidebar.selectbox("Organisation", list(COMPANIES), help="Publicly listed financial-services firms, assessed from public sources only.")
scenario = st.sidebar.radio("Scenario", list(SCENARIOS), index=1, horizontal=True,
                            help="Conservative, Base or Optimistic multipliers on benefits and costs. Definitions are on page 4.")
basis_label = st.sidebar.radio("Value basis", list(BASES.values()), index=1,
                               help="Cash savings are realisable cash. Redeployed capacity is the value of staff time moved to other work and is not a cash saving.")
basis = [k for k, v in BASES.items() if v == basis_label][0]
PAGES = ["1  Decision Brief", "2  Capability Landscape", "3  Opportunity Portfolio", "4  Economics & Scenarios",
         "5  Investment Ranking", "6  Delivery Sequence", "7  Evidence & Assumptions"]
page = st.sidebar.radio("Navigate", PAGES, label_visibility="collapsed")

C = COMPANIES[company]
emp_info = C["employees"]
st.sidebar.markdown("---")
employees = st.sidebar.number_input("Employees in scope", 1000, 500000, int(emp_info["value"]), 500, key=f"emp_{company}",
                                    help="Defaults to the public headcount. Lower it to model a smaller scope, for example one division.")
st.sidebar.caption(f"Public headcount {emp_info['value']:,} as of {emp_info['as_of']}. {emp_info['status']}.")

gl = {}
with st.sidebar.expander("Model settings"):
    default_cph = Config(company=company).g()["cost_per_hour"]
    gl["cost_per_hour"] = st.number_input("Loaded cost per hour (USD)", float(COST_PER_HOUR_SPEC.low), float(COST_PER_HOUR_SPEC.high),
                                          float(default_cph), 1.0, key=f"cph_{company}",
                                          help=COST_PER_HOUR_SPEC.basis)
    gl["discount_rate"] = st.slider("Discount rate", 0.05, 0.20, 0.10, 0.01, key="g_disc")
    gl["assumed_level"] = st.slider("Placeholder level for unassessed dimensions", 1, 5, 3, 1, key="g_assumed",
                                    help="Used in feasibility only where a dimension could not be assessed. It is not a finding.")
    gl["build_exponent"] = st.slider("Build-cost scale exponent", 0.0, 1.0, 0.5, 0.05, key="g_exp",
                                     help="Heuristic: build cost scales with (employees / 50,000) to this power. 0 = no scaling, 1 = proportional.")
    gl["readiness_floor"] = st.slider("Readiness floor", 0.2, 1.0, 0.5, 0.05, key="g_floor",
                                      help="Share of benefit captured even with the weakest foundations.")
with st.sidebar.expander("Advanced settings"):
    gl["ramp_y1"] = st.slider("Benefit ramp, year 1", 0.1, 1.0, 0.4, 0.05, key="g_r1")
    gl["ramp_y2"] = st.slider("Benefit ramp, year 2", 0.1, 1.0, 0.8, 0.05, key="g_r2")
    gl["ramp_y3"] = st.slider("Benefit ramp, year 3", 0.1, 1.0, 1.0, 0.05, key="g_r3")
    gl["integration_pct"] = st.slider("Integration and change cost", 0.0, 1.0, 0.25, 0.05, key="g_int")
    gl["run_floor_pct"] = st.slider("Minimum annual run cost", 0.05, 0.5, 0.15, 0.01, key="g_run")
    gl["weeks_per_year"] = st.slider("Productive weeks per year", 40, 52, 46, 1, key="g_weeks")
    if C["currency"] == "GBP":
        gl["fx_usd_per_gbp"] = st.number_input("USD per GBP", 1.0, 1.6, 1.2528, 0.01, key="g_fx",
                                               help="Federal Reserve H.10, rate for 24 Dec 2024 (source S30). Single-day rate.")
    else:
        gl["fx_usd_per_gbp"] = 1.2528

# page-specific widgets (pages 4 and 5) are mirrored into a store so their values apply on every page
store = st.session_state.setdefault("store", {})
for key in list(st.session_state.keys()):
    if key.startswith(("p_", "w_", "h_")):
        store[key] = st.session_state[key]

params = {uc: {a.key: store[f"p_{uc}_{a.key}"] for a in lst if f"p_{uc}_{a.key}" in store} for uc, lst in USE_CASE_ASSUMPTIONS.items()}
headroom = {uc: store[f"h_{company}_{uc}"] for uc in USE_CASES if f"h_{company}_{uc}" in store}
weights = {k: store.get(f"w_{k}", v) for k, v in DEFAULT_WEIGHTS.items()}

cfg = Config(company=company, employees=int(employees), scenario=scenario, globals_=gl, params=params, headroom=headroom,
             weights=weights, basis=basis)
prio, weight_msg = priority(cfg)
vtab = value_table(cfg)
summary = maturity_summary(company)

st.sidebar.markdown("---")
st.sidebar.download_button("⬇ Download Excel appendix", build_workbook(cfg),
                           file_name=f"TechValue_Lens_{company.replace(' ', '_')}_appendix.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           help="Uses the same organisation, scope, scenario and assumptions as the screen.")

st.markdown(f'<div class="hero"><h1>{company}</h1><p>{C["segment"]} · {C["hq"]} · {C["ticker"]} · Scenario: <b>{scenario}</b> · '
            f'Value basis: <b>{basis_label}</b> · All values in USD</p></div>', unsafe_allow_html=True)
if C["currency"] == "GBP":
    st.caption("Lloyds Banking Group reports in GBP. Its labour-cost anchor is GBP 45.70 per hour (ONS, period unconfirmed), converted at the "
               "USD per GBP rate in Advanced settings (Federal Reserve H.10, 24 Dec 2024). Technology costs are modelled in USD.")


# ================================================================== 1 DECISION BRIEF
def page_brief():
    st.header("Decision Brief")
    help_box("A one-page summary for a decision-maker: how much can be said about this organisation from public evidence, which "
             "opportunities look most worthwhile on the stated assumptions, and what would change that view. Every figure is an "
             "indicative model output, not a forecast.")
    st.write(C["profile"])

    top = prio.iloc[0]
    positive = prio[prio["NPV ($M)"] > 0].head(3)
    cov = f"{summary['assessed']} of {summary['total']}"
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(kpi("Capability coverage", cov, "dimensions assessed from public evidence"), unsafe_allow_html=True)
    c2.markdown(kpi("Maturity (assessed only)", "n/a" if summary["overall"] is None else f"{summary['overall']:.1f} / 5",
                    "mean of assessed dimensions"), unsafe_allow_html=True)
    c3.markdown(kpi("Top-ranked opportunity", USE_CASES[top["uc"]]["short"], f"score {top['Priority score']:.0f} / 100 · {npv_flag(top['NPV ($M)'])}"),
                unsafe_allow_html=True)
    c4.markdown(kpi("Indicative 3-yr NPV, top picks", money(positive["NPV ($M)"].sum()), "positive-NPV items among the top 3, selected basis"),
                unsafe_allow_html=True)

    if summary["coverage"] < 0.6:
        warn_box(f"<b>Limited public evidence.</b> Only {cov} capability dimensions could be assessed for {company}. "
                 "The maturity picture is partial and feasibility uses a placeholder level for the rest (shown as a range). "
                 "Treat the recommendation as a starting hypothesis to test with internal data.")
    if weight_msg:
        warn_box(weight_msg)

    st.subheader("Indicative recommendation")
    for _, r in prio.head(3).iterrows():
        v = vtab[vtab["uc"] == r["uc"]].iloc[0]
        det = feasibility_detail(r["uc"], scores_for(company), cfg.g()["assumed_level"])
        neg = r["NPV ($M)"] <= 0
        st.markdown(
            f'<div class="rec {"neg" if neg else ""}"><b>#{r["Rank"]}  {r["Use case"]}</b> · {npv_flag(r["NPV ($M)"])}<br>'
            f'<span style="color:{INK2}">Cash-only NPV {money(v["Cash NPV ($M)"])} · cash + redeployed capacity NPV {money(v["Total NPV ($M)"])} · '
            f'payback {pay(v["Payback (months)"])} · feasibility {det["point"]:.0f}/100 (range {det["low"]:.0f}-{det["high"]:.0f}) · '
            f'evidence: {v["Public-evidence status"]}</span></div>', unsafe_allow_html=True)
    ordering = _ordering_note()
    if ordering:
        warn_box(ordering)

    d = prio.sort_values("NPV ($M)")
    cash = [vtab.set_index("uc").loc[u, "Cash NPV ($M)"] for u in d["uc"]]
    tot = [vtab.set_index("uc").loc[u, "Total NPV ($M)"] for u in d["uc"]]
    fig = go.Figure()
    fig.add_bar(y=d["Use case"], x=cash, name="Cash savings only", orientation="h", marker_color=BLUE)
    fig.add_bar(y=d["Use case"], x=tot, name="Cash + redeployed capacity", orientation="h", marker_color=AQUA)
    fig.update_layout(barmode="group", title="3-year NPV by opportunity (USD millions). Capacity value is not cash.",
                      xaxis_title="USD millions")
    st.plotly_chart(style_fig(fig, 380), use_container_width=True)

    st.subheader("What would change this answer")
    a, b = st.columns(2)
    with a:
        st.markdown("**Ranking under different weightings**")
        st.dataframe(rank_under_weightings(cfg), hide_index=True, use_container_width=True)
        st.caption("1 = highest priority. If an opportunity keeps a similar rank across weightings, the result is less sensitive to your choice of weights.")
    with b:
        st.markdown("**Ranking under each scenario**")
        rows = []
        for s in SCENARIOS:
            c2_ = Config(**{**cfg.__dict__, "scenario": s})
            p, _ = priority(c2_)
            rows.append({"Scenario": s, "#1": p.iloc[0]["Use case"], "#2": p.iloc[1]["Use case"],
                         "Total NPV, all five ($M)": round(p["NPV ($M)"].sum(), 1)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        top_uc = prio.iloc[0]["uc"]
        name, swing = key_driver(cfg, top_uc)
        st.caption(f"Biggest value driver for the top-ranked opportunity: **{name}** (about {money(swing)} NPV swing for a ±20% move).")

    st.subheader("Evidence gaps to close first")
    gaps = [f"**{DIM_LABEL[d]}**: {NOT_ASSESSED.lower()}." for d in DIM_KEYS if scores_for(company)[d] is None]
    gaps += [f"**{DIM_LABEL[d]}**: only low-confidence evidence ({confidence_for(company, d)['notes'][0] if confidence_for(company, d)['notes'] else 'limited sources'})"
             for d in DIM_KEYS if scores_for(company)[d] is not None and confidence_for(company, d)["label"] == "Low"]
    gaps.append("**Operating volumes** (tickets, documents, cloud spend, contact-centre staff) are analyst placeholders, not company data.")
    for g_ in gaps:
        st.markdown(f"- {g_}")


def _ordering_note():
    """Flag when a negative-NPV opportunity ranks above a positive-NPV one."""
    ranks = prio.reset_index(drop=True)
    for i in range(len(ranks) - 1):
        for j in range(i + 1, len(ranks)):
            if ranks.loc[i, "NPV ($M)"] <= 0 < ranks.loc[j, "NPV ($M)"]:
                return (f"<b>Note on ordering.</b> {ranks.loc[i, 'Use case']} (rank {ranks.loc[i, 'Rank']}) has a negative NPV but ranks above "
                        f"{ranks.loc[j, 'Use case']} (rank {ranks.loc[j, 'Rank']}, positive NPV) because feasibility, risk and speed scores outweigh value at "
                        "the current weights. Increase the Value weight on page 5 to see the order change.")
    return None


# ================================================================== 2 CAPABILITY LANDSCAPE
def page_landscape():
    st.header("Capability Landscape")
    help_box("Each organisation is scored on seven dimensions using a fixed 1-5 rubric (1 = ad hoc, 5 = leading). A dimension is scored only when "
             "public sources directly support it. Where they do not, it is shown as <b>not assessed</b>, which does not mean the capability is missing. "
             "Confidence reflects source credibility, recency, relevance and independent corroboration, not just the number of items.")
    c1, c2, c3 = st.columns(3)
    c1.markdown(kpi("Dimensions assessed", f"{summary['assessed']} of {summary['total']}", "evidence coverage"), unsafe_allow_html=True)
    c2.markdown(kpi("Maturity, assessed dimensions", "n/a" if summary["overall"] is None else f"{summary['overall']:.1f} / 5",
                    "mean of assessed levels only; unassessed are excluded, not zero"), unsafe_allow_html=True)
    es = summary["avg_evidence_strength"]
    c3.markdown(kpi("Average evidence strength", "n/a" if es is None else f"{es:.2f}", "0 to 1, assessed dimensions only"), unsafe_allow_html=True)
    st.caption("Because coverage differs between organisations, compare dimension by dimension rather than on the overall number.")

    left, right = st.columns(2)
    with left:
        sc = scores_for(company)
        assessed = [d for d in DIM_KEYS if sc[d] is not None]
        if len(assessed) >= 3:
            lab = [DIM_LABEL[d] for d in assessed]
            vals = [sc[d] for d in assessed]
            fig = go.Figure(go.Scatterpolar(r=vals + vals[:1], theta=lab + lab[:1], fill="toself", opacity=.55, line=dict(color=BLUE, width=2)))
            fig.update_layout(title="Assessed dimensions only", polar=dict(radialaxis=dict(range=[0, 5], tickvals=[1, 2, 3, 4, 5], gridcolor=GRID)),
                              showlegend=False)
        else:
            fig = go.Figure(go.Bar(x=[DIM_LABEL[d] for d in assessed], y=[sc[d] for d in assessed], marker_color=BLUE))
            fig.update_layout(title="Assessed dimensions only", yaxis=dict(range=[0, 5]))
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)
        n_un = summary["total"] - summary["assessed"]
        if n_un:
            st.caption(f"{n_un} dimension(s) not shown because they are not assessed: " + ", ".join(DIM_LABEL[d] for d in summary["unassessed"]) + ".")
    with right:
        z = [[(COMPANIES[n]["assessments"][d]["score"] if COMPANIES[n]["assessments"][d]["score"] is not None else None) for n in COMPANIES]
             for d in DIM_KEYS]
        txt = [["n/a" if v is None else str(v) for v in row] for row in z]
        hm = go.Figure(go.Heatmap(z=z, x=list(COMPANIES), y=[DIM_LABEL[d] for d in DIM_KEYS], zmin=1, zmax=5, text=txt, texttemplate="%{text}",
                                  colorscale=[[0, "#cde2fb"], [.5, "#3987e5"], [1, "#0d366b"]], xgap=2, ygap=2, hoverongaps=False,
                                  colorbar=dict(title="Level")))
        hm.update_layout(title="All organisations (n/a = not assessed)", yaxis=dict(autorange="reversed"))
        hm.update_xaxes(tickangle=-20)
        st.plotly_chart(style_fig(hm, 420), use_container_width=True)

    st.subheader(f"{company}: level by dimension")
    mt = maturity_table(company).copy()
    mt["Level (1-5)"] = mt["Level (1-5)"].apply(lambda v: "Not assessed" if pd.isna(v) else str(int(v)))
    st.dataframe(mt, hide_index=True, use_container_width=True)

    for d in DIM_KEYS:
        a = C["assessments"][d]
        conf = confidence_for(company, d)
        title = f"{DIM_LABEL[d]}  -  " + (f"level {a['score']} ({LEVELS[a['score']]})" if a["score"] is not None else NOT_ASSESSED)
        with st.expander(title):
            st.markdown(pill(conf["label"]) + f" &nbsp; {a['rationale']}", unsafe_allow_html=True)
            st.markdown(f"**Limits and what would change this:** {a['limits']}")
            if conf["label"] != "Not assessed":
                st.caption(f"Evidence strength {conf['strength']:.2f} · {conf['n_direct']} direct item(s) · {conf['n_origins']} independent origin(s). "
                           + " ".join(conf["notes"]))
            if a["evidence"]:
                st.markdown("**Evidence reviewed**")
                for e in a["evidence"]:
                    tag = "direct" if e["relevance"] == "direct" else "context only"
                    srcs = "; ".join(f"[{s}]({SOURCES[s]['url']}) ({KIND_LABEL[SOURCES[s]['kind']]}, {SOURCES[s]['published'] or 'date not verified'})"
                                     for s in e["sources"])
                    flag = " ⚠ confirm originating source" if e.get("verify") else ""
                    st.markdown(f"- *{tag}*: {e['text']}  {srcs}{flag}")
            else:
                st.markdown("*No evidence items were identified in the sources reviewed.*")
            st.markdown("**Rubric**")
            for lvl, desc in enumerate(RUBRIC[d], 1):
                mark = "**→**" if a["score"] == lvl else "&nbsp;&nbsp;"
                st.markdown(f"{mark} **{lvl} {LEVELS[lvl]}**: {desc}", unsafe_allow_html=True)


# ================================================================== 3 OPPORTUNITY PORTFOLIO
def page_portfolio():
    st.header("Opportunity Portfolio")
    help_box("Five candidate technology and AI opportunities. For each: the value it targets, main risks, who would own it, what public sources "
             "show about activity at this organisation, and how well assessed capabilities fit what the use case needs (feasibility). "
             "<b>Public evidence is not the same as actual capability</b>: 'no evidence identified' only means nothing was found in the sources reviewed.")
    sc = scores_for(company)
    g = cfg.g()
    rows = []
    for uc, u in USE_CASES.items():
        det = feasibility_detail(uc, sc, g["assumed_level"])
        hp = headroom_prior(company, uc)
        rows.append({"Use case": u["name"], "Public-evidence status": hp["status"], "Feasibility": round(det["point"]),
                     "Feasibility range": f"{det['low']:.0f} to {det['high']:.0f}", "Weight on assessed dimensions": f"{det['coverage']:.0%}",
                     "Inherent risk (1-5)": u["inherent_risk"], "Months to first value": u["months_to_value"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True,
                 column_config={"Feasibility": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d")})
    st.caption("Feasibility range: unassessed dimensions are set to the placeholder level ±1. The point value uses the placeholder level itself.")

    for uc, u in USE_CASES.items():
        hp = headroom_prior(company, uc)
        with st.expander(u["name"]):
            a, b = st.columns(2)
            a.markdown(f"**Value lever**  \n{u['lever']}")
            a.markdown(f"**Key risks / feasibility questions**  \n{u['risks']}")
            a.markdown(f"**Suggested owner**  \n{u['owner']}")
            b.markdown(f"**Success measures**  \n{u['kpis']}")
            b.markdown(f"**Needs first**  \n{u['depends']}")
            links = src_links(hp["sources"])
            b.markdown(f"**Public evidence at {company}: {hp['status']}**  \n{hp['note']} {('(' + links + ')') if links else ''}")
            fit = u["fit"]
            df = pd.DataFrame({"Dimension": [DIM_LABEL[d] for d in fit], "Weight": list(fit.values()),
                               "Level used": [sc[d] if sc[d] is not None else g["assumed_level"] for d in fit],
                               "Basis": ["Assessed" if sc[d] is not None else "Placeholder (not assessed)" for d in fit]})
            df["Points"] = df["Weight"] * df["Level used"] / 5 * 100
            fig = px.bar(df.sort_values("Points"), x="Points", y="Dimension", orientation="h", color="Basis",
                         color_discrete_map={"Assessed": UC_COLOR[uc], "Placeholder (not assessed)": "#c3c2b7"},
                         title=f"Feasibility contributions (total {df['Points'].sum():.0f} / 100)")
            st.plotly_chart(style_fig(fig, 300), use_container_width=True, key=f"fit_{uc}")


# ================================================================== 4 ECONOMICS & SCENARIOS
def page_economics():
    st.header("Economics & Scenarios")
    help_box("A three-year indicative business case for each opportunity. Benefits are split into <b>cash savings</b> (money actually saved) and "
             "<b>redeployed capacity</b> (staff time moved to other work, not a cash saving). Costs are one-off build and integration plus yearly running "
             "cost. Everything is driven by the assumptions below, which you can change.")
    t_assume, t_res, t_cash, t_scen, t_sens, t_form = st.tabs(
        ["Assumptions", "Results", "Capacity vs cash", "Scenarios", "Sensitivity", "Formulas & method"])

    with t_assume:
        st.caption("Each assumption shows its type (public fact, analyst assumption or modelling heuristic) and basis in the tooltip. "
                   "None of these are company-reported operating figures. The full register is on page 7.")
        st.markdown(f"**Opportunity headroom.** {HEADROOM_BASIS}")
        for uc, lst in USE_CASE_ASSUMPTIONS.items():
            with st.expander(USE_CASES[uc]["name"]):
                hp = headroom_prior(company, uc)
                key = f"h_{company}_{uc}"
                st.slider(f"Headroom (prior range {hp['low']:.0%} to {hp['high']:.0%}; status: {hp['status']})", 0.0, 1.0,
                          float(store.get(key, hp["central"])), 0.05, key=key,
                          help=f"{hp['note']} Default is a prior set from the evidence status, not a finding.")
                cols = st.columns(2)
                for i, a in enumerate(lst):
                    k = f"p_{uc}_{a.key}"
                    t = type(a.default)
                    cur = store.get(k, a.default)
                    cols[i % 2].slider(f"{a.name} ({a.unit})", t(a.low), t(a.high), t(cur), t(a.step), key=k,
                                       help=f"{a.definition} Type: {a.kind}. Basis: {a.basis}")
                p = cfg.p(uc)
                if p.get("cash_share", 0) + p.get("redeploy_share", 0) > 1:
                    st.warning("Cash share plus redeployed share exceeds 100%. The redeployed share is reduced so the total is 100%.")

    with t_res:
        show = vtab.drop(columns=["uc"]).copy()
        show["ROI (3-yr, undiscounted)"] = show["ROI (3-yr, undiscounted)"].apply(lambda x: None if x is None or pd.isna(x) else x * 100)
        show.insert(2, "Value status", [npv_flag(x) for x in show["NPV ($M)"]])
        st.dataframe(show, hide_index=True, use_container_width=True, column_config={
            "Headroom assumed": st.column_config.NumberColumn(format="%.0f%%", help="Share of the opportunity assumed still to capture (editable on the Assumptions tab)."),
            "Feasibility": st.column_config.NumberColumn(format="%.0f"),
            "Cash NPV ($M)": st.column_config.NumberColumn(format="%.1f"),
            "Total NPV ($M)": st.column_config.NumberColumn(format="%.1f"),
            "NPV ($M)": st.column_config.NumberColumn(format="%.1f", help=f"Selected basis: {basis_label}"),
            "3-yr benefit ($M)": st.column_config.NumberColumn(format="%.1f"), "3-yr cost ($M)": st.column_config.NumberColumn(format="%.1f"),
            "ROI (3-yr, undiscounted)": st.column_config.NumberColumn(format="%.0f%%"),
            "Payback (months)": st.column_config.NumberColumn(format="%.0f", help="Empty means no payback within three years.")})
        st.caption("Headroom column shows the share of the opportunity assumed still to capture. Empty payback means no payback within three years.")
        fig = go.Figure()
        fig.add_bar(x=vtab["Use case"], y=vtab["3-yr benefit ($M)"], name="3-yr benefit (selected basis)", marker_color=BLUE)
        fig.add_bar(x=vtab["Use case"], y=vtab["3-yr cost ($M)"], name="3-yr cost", marker_color=ORANGE)
        fig.update_layout(barmode="group", yaxis_title="USD millions")
        st.plotly_chart(style_fig(fig), use_container_width=True)

    by_name = {u["name"]: k for k, u in USE_CASES.items()}
    with t_cash:
        pick = by_name[st.selectbox("Use case", list(by_name), key="cash_pick")]
        v = value_case(cfg, pick)
        b = v["bridge"]
        st.markdown(f"**Steady-state year, {scenario} scenario.** Gross capacity released: **{b['gross_hours']:,.0f} hours** "
                    f"(about {b['fte_equivalent']:,.0f} full-time equivalents).")
        if pick == "uc5":
            st.info("Cloud cost optimisation is a direct cash saving on the cloud bill, so there is no capacity conversion step.")
        else:
            sb = SCENARIOS[scenario]["benefit"]
            fig = go.Figure(go.Waterfall(
                x=["Gross value of released time", "Readiness haircut", "Not converted (absorbed)", "Redeployed capacity (non-cash)", "Cash savings"],
                measure=["absolute", "relative", "relative", "total", "total"],
                y=[b["gross_value"] / 1e6, -(b["gross_value"] - b["after_readiness"]) / 1e6, -b["unconverted_value"] / 1e6,
                   b["redeployed_value"] / 1e6, b["cash_from_time"] / 1e6],
                connector=dict(line=dict(color=GRID))))
            fig.update_layout(title="From released time to cash savings (USD millions per year, before scenario factor)", showlegend=False)
            st.plotly_chart(style_fig(fig, 380), use_container_width=True)
            st.caption("Released time becomes cash only if it reduces spend (hiring avoided, overtime, contractors). Time moved to other work has value but is not "
                       "cash. Time absorbed as slack is not valued. The conversion shares are editable assumptions.")
            if pick == "uc4":
                st.markdown(f"**User waiting time avoided:** {b['wait_hours_unmonetised']:,.0f} hours per year, "
                            f"{'not monetised' if b['wait_value_included'] == 0 else 'monetised at ' + format(cfg.p('uc4')['wait_value_pct'], '.0%') + ' of labour cost'}. "
                            "Waiting time is a service-level improvement, not handler labour, so it is not valued at the labour rate by default.")
        yrs = ["Year 0", "Year 1", "Year 2", "Year 3"]
        cash_flow_c = v["metrics"]["cash"]["cash_flows"]
        cash_flow_t = v["metrics"]["total"]["cash_flows"]
        fig = go.Figure()
        fig.add_bar(x=yrs, y=[x / 1e6 for x in cash_flow_c], name="Net, cash savings only", marker_color=BLUE)
        fig.add_bar(x=yrs, y=[x / 1e6 for x in cash_flow_t], name="Net, cash + redeployed capacity", marker_color=AQUA)
        fig.update_layout(barmode="group", title="Net cash flow by year (USD millions)", yaxis_title="USD millions")
        st.plotly_chart(style_fig(fig, 340), use_container_width=True)
        st.caption(f"Readiness factor {v['realization']:.0%} · headroom {v['headroom']:.0%} · feasibility {v['feasibility']['point']:.0f} "
                   f"(range {v['feasibility']['low']:.0f}-{v['feasibility']['high']:.0f}).")

    with t_scen:
        st.markdown("**How scenarios are derived.** Each scenario multiplies the steady-state benefit (cash and capacity) and all costs (build, integration, run). "
                    "Nothing else changes.")
        st.dataframe(pd.DataFrame([{"Scenario": k, "Benefit multiplier": v["benefit"], "Cost multiplier": v["cost"], "Rationale": v["why"]}
                                   for k, v in SCENARIOS.items()]), hide_index=True, use_container_width=True)
        rows = []
        for uc in USE_CASES:
            r = {"Use case": USE_CASES[uc]["name"]}
            for s in SCENARIOS:
                vv = value_case(cfg, uc, s)
                r[f"{s}: cash NPV ($M)"] = round(vv["metrics"]["cash"]["npv"] / 1e6, 1)
                r[f"{s}: cash+capacity NPV ($M)"] = round(vv["metrics"]["total"]["npv"] / 1e6, 1)
            rows.append(r)
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        st.caption("These are modelled outcomes under stated assumptions. They are not predictions or company-reported savings.")

    with t_sens:
        pick = by_name[st.selectbox("Use case", list(by_name), key="sens_pick")]
        s = sensitivity(cfg, pick).head(10).iloc[::-1]
        base = s["Base NPV ($M)"].iloc[0]
        fig = go.Figure()
        fig.add_bar(y=s["Assumption"], x=s["NPV at low ($M)"] - base, base=base, orientation="h", name="Assumption lower by 20%", marker_color=ORANGE)
        fig.add_bar(y=s["Assumption"], x=s["NPV at high ($M)"] - base, base=base, orientation="h", name="Assumption higher by 20%", marker_color=BLUE)
        fig.update_layout(barmode="overlay", title=f"NPV sensitivity, {USE_CASES[pick]['short']} (base {money(base)}; selected basis)",
                          xaxis_title="NPV, USD millions")
        st.plotly_chart(style_fig(fig, 460), use_container_width=True)
        st.dataframe(s.iloc[::-1][["Assumption", "Scope", "Low value", "High value", "NPV at low ($M)", "NPV at high ($M)", "Swing ($M)"]],
                     hide_index=True, use_container_width=True)
        st.caption("One assumption moved at a time by ±20%, limited to its allowed range. A large swing means the result depends heavily on that assumption, "
                   "so it should be validated first.")

    with t_form:
        g = cfg.g()
        st.markdown(f"""
**Metrics**

| Metric | Formula | Notes |
|---|---|---|
| Net cash flow, year t | benefit(t) - running cost(t); year 0 = - one-off cost | Cash-only basis uses cash savings; the other basis adds redeployed capacity value |
| 3-year NPV | CF0 + CF1/(1+r) + CF2/(1+r)² + CF3/(1+r)³, r = {g['discount_rate']:.0%} | Discounted. Year 0 is not discounted |
| 3-year ROI (undiscounted) | (total benefit - total cost) / total cost | Not discounted, so it can be positive while NPV is negative |
| Payback | months until cumulative undiscounted net cash turns positive | Linear within a year; empty if not reached in 3 years |

**Benefits (steady state).** Released hours = volume × time saved per unit × adoption. Value of released time = hours × headroom × loaded cost per hour
(${g['cost_per_hour']:,.2f}). Multiply by the readiness factor (floor + (1 - floor) × feasibility/100). Split into cash savings, redeployed capacity and
absorbed slack using the cash and redeploy shares. Benefits ramp {g['ramp_y1']:.0%} / {g['ramp_y2']:.0%} / {g['ramp_y3']:.0%} over years 1-3.

**Costs.** One-off = base build × (employees / {BUILD_REFERENCE_EMPLOYEES:,})^{g['build_exponent']:g} × (1 + integration {g['integration_pct']:.0%}). Running cost = the higher of
volume-based cost and {g['run_floor_pct']:.0%} of the one-off cost, never below 50% of steady state in ramp years.
""")
        st.markdown("**How the build-cost scale heuristic changes the estimate.** The scale exponent is a simple heuristic, not an industry costing method. "
                    "Compare the base-build multiplier it produces at different headcounts:")
        sizes = [5_000, 10_000, 50_000, 100_000, 300_000]
        st.dataframe(pd.DataFrame({"Employees": sizes, **{f"Exponent {e}": [round((n / BUILD_REFERENCE_EMPLOYEES) ** e, 2) for n in sizes] for e in (0.0, 0.25, 0.5, 0.75, 1.0)}}),
                     hide_index=True, use_container_width=True)
        st.caption(f"Current exponent {g['build_exponent']:g}. At {cfg.n_employees():,} employees the multiplier is "
                   f"{(cfg.n_employees() / BUILD_REFERENCE_EMPLOYEES) ** g['build_exponent']:.2f}. Real build costs depend on integration complexity, not headcount.")


# ================================================================== 5 INVESTMENT RANKING
def page_ranking():
    st.header("Investment Ranking")
    help_box("Each opportunity gets four scores out of 100, combined with weights you control. The ranking is a <b>decision aid</b>, not an objective answer: "
             "change the weights to see how much the order depends on what you value most.")
    cols = st.columns(4)
    for col, k in zip(cols, DEFAULT_WEIGHTS):
        col.slider(f"{k} weight", 0, 100, int(store.get(f"w_{k}", DEFAULT_WEIGHTS[k])), 5, key=f"w_{k}")
    st.caption("Weights are normalised to 100%, so only their proportions matter.")
    if weight_msg:
        st.warning(weight_msg)

    show = prio[["Rank", "Use case", "Value status", "Priority score", "Value score", "Feasibility score", "Risk score", "Speed score", "NPV ($M)"]].copy()
    show["Value status"] = [npv_flag(x) for x in prio["NPV ($M)"]]
    pc = lambda: st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f")
    st.dataframe(show, hide_index=True, use_container_width=True, column_config={
        "Priority score": pc(), "Value score": pc(), "Feasibility score": pc(), "Risk score": pc(), "Speed score": pc(),
        "NPV ($M)": st.column_config.NumberColumn(format="%.1f", help=f"Selected basis: {basis_label}")})
    note = _ordering_note()
    if note:
        warn_box(note)

    a, b = st.columns(2)
    with a:
        fig = go.Figure()
        for _, r in prio.iterrows():
            neg = r["NPV ($M)"] <= 0
            fig.add_trace(go.Scatter(
                x=[r["Feasibility score"]], y=[r["Value score"]], mode="markers+text", name=r["Use case"] + (" (negative NPV)" if neg else ""),
                marker=dict(size=max(16, r["Priority score"] * .55), color="#ffffff" if neg else UC_COLOR[r["uc"]],
                            line=dict(width=3, color=UC_COLOR[r["uc"]]), symbol="circle-open" if neg else "circle"),
                text=[f"#{r['Rank']}"], textposition="middle center", textfont=dict(color=UC_COLOR[r["uc"]] if neg else "#fff", size=12)))
        fig.update_layout(title="Value vs feasibility (hollow = negative NPV; size = priority score)",
                          xaxis_title="Feasibility (0-100)", yaxis_title="Value score (0-100)")
        fig.update_xaxes(range=[0, 105])
        fig.update_yaxes(range=[-8, 108])
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)
    with b:
        fig = go.Figure()
        for name, col, c in [("Value pts", "Value", BLUE), ("Feasibility pts", "Feasibility", ORANGE), ("Risk pts", "Risk", AQUA), ("Speed pts", "Speed", MAGENTA)]:
            fig.add_bar(y=prio["Use case"], x=prio[name], name=col, orientation="h", marker_color=c)
        fig.update_layout(barmode="stack", title="What drives each priority score (weighted points)", xaxis_title="Points",
                          yaxis=dict(autorange="reversed"))
        st.plotly_chart(style_fig(fig, 420), use_container_width=True)

    with st.expander("How each score is calculated"):
        st.markdown("""
- **Value score** = the opportunity's NPV (selected basis) divided by the best positive NPV among the five, ×100. Negative or zero NPV scores 0.
- **Feasibility score** = weighted fit between assessed capability levels and what the use case needs (0-100). Unassessed dimensions use the placeholder level.
- **Risk score** = 100 × (5 - effective risk) / 4. Effective risk = inherent use-case risk - 0.5 × (governance level - 3). Without an assessed governance level there is no mitigation credit.
- **Speed score** = 100 × (1 - months to first value / 24).
- **Priority score** = weighted average of the four scores using the normalised weights.
""")

    st.subheader("What drives each ranking")
    rows = []
    for _, r in prio.iterrows():
        drv, sw = key_driver(cfg, r["uc"])
        pts = {k: r[f"{k} pts"] for k in ["Value", "Feasibility", "Risk", "Speed"]}
        lead = max(pts, key=pts.get)
        rows.append({"Rank": r["Rank"], "Use case": r["Use case"], "Largest scoring factor": f"{lead} ({pts[lead]:.0f} pts)",
                     "Value driver to validate": drv, "NPV swing ±20% ($M)": round(sw, 1),
                     "Effective risk": round(r["Effective risk (1-5)"], 1), "Months to first value": r["Months to first value"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.subheader("Ranking under alternative weightings")
    st.dataframe(rank_under_weightings(cfg), hide_index=True, use_container_width=True)


# ================================================================== 6 DELIVERY SEQUENCE
def page_sequence():
    st.header("Delivery Sequence")
    help_box("An indicative order of work built from the findings on the earlier pages. <b>This is a rules-based planning heuristic, not an optimised "
             "schedule.</b> Opportunities with positive NPV are scheduled in priority order. If a needed capability is below the required level, a foundation "
             "workstream comes first. If it could not be assessed, a short internal validation step comes first.")
    cfg.max_parallel = st.slider("Maximum use-case pilots running at once", 1, 3, 2, 1, key="max_parallel")
    rm = roadmap(cfg, prio)
    plan = rm["plan"]
    st.caption("Rules: (1) only positive-NPV opportunities are scheduled; (2) gaps create foundation work, unknowns create validation; (3) a use case waits for its "
               "foundations; (4) high-risk use cases (effective risk ≥ 3.5) pass a one-month governance gate; (5) parallel pilots are capped; "
               "(6) scale follows a pilot only if success measures are met. Kick-off is assumed to be January 2027.")
    if plan.empty:
        st.warning("No opportunity has a positive NPV on the current assumptions, so nothing is scheduled. Review the assumptions on page 4.")
    else:
        fig = px.timeline(plan, x_start="Start", x_end="Finish", y="Workstream", color="Stage",
                          color_discrete_map={"Validate": "#c3c2b7", "Build foundation": ORANGE, "Governance gate": VIOLET, "Pilot": BLUE, "Scale": AQUA},
                          hover_data=["Owner", "Why here"])
        fig.update_yaxes(autorange="reversed", title="")
        fig.update_layout(legend_title_text="")
        st.plotly_chart(style_fig(fig, 90 + 40 * len(plan)), use_container_width=True)
        st.dataframe(plan[["Workstream", "Stage", "Owner", "Start month", "Duration (months)", "Depends on", "Key risk", "Success measure", "Why here"]],
                     hide_index=True, use_container_width=True)

    st.subheader("How maturity findings, ranking and the plan connect")
    st.dataframe(rm["trace"], hide_index=True, use_container_width=True)
    st.caption("Each row compares a capability the use case needs with the assessed level, and shows the resulting roadmap action.")
    if not rm["held"].empty:
        st.subheader("Held for re-testing")
        st.dataframe(rm["held"], hide_index=True, use_container_width=True)
        st.caption("These opportunities are not scheduled because their NPV is not positive on the current assumptions and basis. Validate the listed driver "
                   "or switch the value basis before ruling them out.")


# ================================================================== 7 EVIDENCE & ASSUMPTIONS
def page_evidence():
    st.header("Evidence & Assumptions")
    help_box("Everything behind the numbers: the assumption register, the sources with their type, date and independence, how each result is computed, "
             "and what this analysis cannot tell you.")
    t1, t2, t3, t4 = st.tabs(["Assumption register", "Sources", "Method", "Limits & disclaimer"])
    with t1:
        reg = assumption_register(cfg)
        scope = st.selectbox("Scope", ["All"] + list(reg["Scope"].unique()), key="reg_scope")
        if scope != "All":
            reg = reg[reg["Scope"] == scope]
        st.dataframe(reg, hide_index=True, use_container_width=True)
        st.caption("Type: **Public fact** is sourced; **Analyst assumption** is a placeholder or judgement; **Modelling heuristic** is a convenience rule, not an "
                   "established method. NPV swing is the change in NPV (selected basis) for a ±20% move, summed across use cases for global assumptions.")
        st.markdown("**Organisation headcount used as the default scope**")
        st.dataframe(pd.DataFrame([{"Organisation": n, "Employees": c["employees"]["value"], "As of": c["employees"]["as_of"],
                                    "Status": c["employees"]["status"], "Sources": ", ".join(c["employees"]["sources"])} for n, c in COMPANIES.items()]),
                     hide_index=True, use_container_width=True)
    with t2:
        df = pd.DataFrame([{"ID": k, "Source": v["title"], "Type": KIND_LABEL[v["kind"]], "Origin group": v["origin"],
                            "Published": v["published"] or "not verified", "Accessed": v["accessed"],
                            "Full text read": "no (search summary)" if not v["full_text_reviewed"] else "yes", "Link": v["url"], "Note": v["note"]}
                           for k, v in SOURCES.items()])
        st.dataframe(df, hide_index=True, use_container_width=True,
                     column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")})
        st.caption("Sources with the same origin group report the same announcement or story and count as one when assessing confidence. "
                   "Publication dates are shown only where they could be read from the source or its URL. Search-result summaries, not full documents, were reviewed; "
                   "read the primary documents before relying on a figure.")
    with t3:
        st.markdown("""
**1. Capability levels.** Seven dimensions are scored on a written 1-5 rubric using integers only. A level is awarded when public sources directly support it; each score records
why it is not higher. Dimensions without direct evidence are **not assessed** and are excluded from averages, never counted as zero.

**2. Evidence confidence.** For each direct evidence item: source credibility (primary filing 1.0, company 0.8, press or analyst 0.7, vendor 0.5, aggregator 0.4) × recency
(1.0 within 3 years, 0.85 to 6 years, 0.6 older, 0.85 if undated). Sources reporting the same announcement are merged into one origin. Strength = 1 - Π(1 - origin score).
High needs strength ≥ 0.80 and two or more independent origins; Medium ≥ 0.55; otherwise Low.

**3. Feasibility.** Weighted average of capability levels for what each use case needs, ×20 to give 0-100. Unassessed dimensions use a placeholder level, and a range is
shown using the placeholder ±1.

**4. Opportunity headroom.** The share of the opportunity assumed still to capture. It is a prior set from the public-evidence status and is editable, because not finding
evidence of a capability does not show it is absent.

**5. Economics.** See the Formulas tab on page 4: capacity released, conversion to cash savings or redeployed capacity, one-off and running costs, NPV, undiscounted ROI and payback.

**6. Ranking and delivery sequence.** Weighted scoring (page 5) and a rules-based sequencing heuristic (page 6). Neither is an optimisation.
""")
    with t4:
        st.markdown("""
- Maturity levels are **outside-in judgements from public information**. They do not reflect internal data, systems or documents, and the organisations have not reviewed them.
- Not finding public evidence of a capability is **not evidence that it is absent**.
- Operating volumes (tickets, documents, cloud spend, contact-centre staff) and unit costs are **analyst placeholders**, not company-reported figures.
- Headcount for Ally Financial and Lloyds Banking Group comes from third-party aggregators (Lloyds sources conflict); confirm in the annual reports.
- Time saved is not all cashable. Cash savings and redeployed capacity are reported separately for that reason.
- Several sources are vendor- or company-authored. Only search-result summaries were reviewed, not full documents.
- Results show relative order and order of magnitude under stated assumptions. No accuracy, forecast or realised saving is claimed.
- This is a deterministic analytical model. It does not use machine learning or a language model to produce its numbers.
""")
        st.info(DISCLAIMER)


PAGE_FN = {PAGES[0]: page_brief, PAGES[1]: page_landscape, PAGES[2]: page_portfolio, PAGES[3]: page_economics,
           PAGES[4]: page_ranking, PAGES[5]: page_sequence, PAGES[6]: page_evidence}
PAGE_FN[page]()

st.markdown(f'<div class="footer"><b>{PRODUCT}</b> · {DISCLAIMER}</div>', unsafe_allow_html=True)
