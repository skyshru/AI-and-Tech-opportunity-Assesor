# TechValue Lens

**Understanding the value behind technology investments.**

## 1. Product overview

TechValue Lens is an independent decision-support application that helps users explore publicly observable enterprise technology
capabilities, compare potential technology and AI investment opportunities, and evaluate the assumptions behind indicative business cases.

It brings together public-source research, structured capability assessments, quantitative modelling and investment prioritisation.
It is a deterministic analytical model. It does not use machine learning or a language model to produce its numbers.

It is an **independent portfolio case study using public information**. It has no clients, no commercial origin and no adoption by any
organisation, and the organisations it examines have not reviewed or endorsed it.

## 2. Problem being explored

Technology and AI investment cases are often presented as a single number whose assumptions are hidden. Three things make them hard to trust:

- **Evidence is uneven.** A company not publicly describing a capability does not mean it lacks one, yet missing evidence is often silently scored as weakness (or strength).
- **Time saved is not cash saved.** Productivity benefits are routinely booked as if they were reductions in spend.
- **Rankings look more objective than they are.** A weighted score hides how much the answer depends on the weights and on a few assumptions.

TechValue Lens makes those three issues visible: it separates evidence from inference, cash savings from released capacity, and ranking from judgement.

## 3. Intended users and decisions supported

- **Technology and strategy leaders** deciding where to look first among several candidate investments.
- **Analysts and reviewers** who want to inspect, challenge and change the assumptions behind a business case.
- **Learners** studying how a capability assessment, a value model and a prioritisation fit together.

It supports questions such as: *Where is the public evidence strong or thin? Which opportunities look worthwhile on stated assumptions, in cash terms and in
capacity terms? Which assumptions would change the answer? What would need to be true first?* It does not replace internal data, a pilot or a formal business case.

## 4. Organisations and scope of the case studies

Four publicly listed financial-services organisations, chosen for varied size and for the amount of public material available.

| Organisation | Segment | Employees used (default) | Headcount status | Dimensions assessed |
|---|---|---|---|---|
| Capital One | US consumer bank and card issuer | 52,600 (31 Dec 2024) | Company-reported; verified | 3 of 7 |
| JPMorgan Chase | Global universal bank | 317,233 (31 Dec 2024) | Company-reported; verified | 5 of 7 |
| Ally Financial | US digital direct bank | 10,700 (31 Dec 2024) | Third-party aggregator; not confirmed | 4 of 7 |
| Lloyds Banking Group | UK retail and commercial bank | 61,000 (31 Dec 2024, rounded) | Unresolved: sources conflict (61,228 vs over 66,000) | 5 of 7 |

Employee scope is editable in the sidebar. All values are in USD with no currency conversion (see section 12).

## 5. How the assessment works

1. **Capability Landscape**: score seven dimensions from public evidence, or mark them *not assessed*.
2. **Opportunity Portfolio**: describe five candidate use cases and fit each to the assessed capabilities (feasibility).
3. **Economics & Scenarios**: estimate three-year cash savings, redeployed capacity, costs, NPV, ROI and payback, with scenarios and sensitivity.
4. **Investment Ranking**: combine value, feasibility, risk and speed with adjustable weights.
5. **Delivery Sequence**: turn the findings into a rules-based indicative order of work, with foundations, validation and dependencies.
6. **Decision Brief** summarises the above and lists what would change the answer. **Evidence & Assumptions** holds the sources and the full assumption register.

## 6. Maturity scoring methodology

- Seven dimensions: Technology & Cloud, Data Foundations, AI Capability, Governance & Risk, Talent & Skills, Operating Model, Adoption & Change.
- A written five-level rubric (1 Ad hoc to 5 Leading). Scores are **integers only**; there is no false decimal precision.
- A level is awarded only when **direct** public evidence supports it. Each score records why it is not higher. Indirect items are shown as context and never scored.
- Where there is no direct evidence the dimension is **"Not assessed: insufficient public evidence"**. It is excluded from averages (never counted as zero), and the app shows
  coverage (for example 5 of 7) separately from the overall score. Because coverage differs between organisations, compare dimension by dimension.
- **Evidence confidence** is not a count of items. Each direct item scores source credibility (primary filing 1.0, company 0.8, press or analyst 0.7, vendor 0.5, aggregator 0.4)
  × recency (1.0 within 3 years, 0.85 to 6 years, 0.6 older, 0.85 if undated). Sources reporting the same announcement share an *origin* and count once. Strength = 1 − Π(1 − origin score).
  **High** needs strength ≥ 0.80 and two or more independent origins; **Medium** ≥ 0.55; otherwise **Low**.
- Absence of evidence is not treated as absence of capability anywhere in the product.

## 7. Opportunity portfolio

| Use case | Value lever | Main risks |
|---|---|---|
| Internal knowledge assistant | Less time searching policies and documents | Document quality, access control, privacy, hallucination, adoption |
| Customer-support agent assist | Less after-call work, more consistent responses | Human review, integration, quality, escalation, customer data |
| Document intake and extraction | Less manual classification and data entry | Accuracy by document type, exceptions, auditability, PII |
| IT service-desk triage | Better routing, faster resolution | Ticket taxonomy, integration, security, change adoption |
| Cloud cost anomaly and rightsizing | Less waste, better cost visibility | Workload criticality, SLAs, approval gates, false positives |

**Public-evidence status** (live at scale / live or pilot / adjacent activity / *no evidence identified in sources reviewed*) is kept separate from the
**headroom assumption** (the share of the opportunity assumed still to capture). Headroom defaults are priors, not findings, and are editable: for "no evidence identified" the default is
75% (range 50-100%), not 100%.

## 8. Financial modelling methodology

All figures are indicative model outputs under stated assumptions. They are not company-reported savings and not predictions.

- **Gross productive capacity released** = volume × time saved × adoption (hours; shown with a full-time-equivalent figure).
- **Value of released capacity** = hours × headroom × loaded cost per hour × readiness factor, where readiness = floor + (1 − floor) × feasibility.
- **Conversion**: released value is split into **cash savings** (reduced hiring, overtime, contractors), **redeployed capacity** (non-cash) and **absorbed slack** (not valued). The shares are
  explicit assumptions. Cloud cost optimisation is a direct cash saving on the cloud bill.
- **IT service desk**: handler time is labour. **User waiting time is not monetised by default**; it is reported as hours avoided and can optionally be valued at a chosen share of labour cost, as capacity, never as cash.
- **Costs**: one-off = base build × (employees / 50,000)^exponent × (1 + integration cost); running cost = the higher of volume-based cost and a share of the one-off cost. The scale exponent (default 0.5) is a
  **heuristic, not an established costing method**; the app shows how it changes the estimate.
- **Metrics** (formulas shown in the app and the workbook):
  - 3-year **NPV** = CF0 + CF1/(1+r) + CF2/(1+r)² + CF3/(1+r)³ (discounted).
  - 3-year **ROI** = (total benefit − total cost) / total cost (**undiscounted**; can be positive while NPV is negative).
  - **Payback** = months until cumulative undiscounted net cash turns positive (blank if not within three years).
- **Scenarios** multiply steady-state benefit and all costs: Conservative (×0.60 benefit, ×1.25 cost), Base (×1, ×1), Optimistic (×1.30, ×0.90).
- **Sensitivity**: each assumption is moved ±20% (within its allowed range) and the NPV swing is shown, so the assumptions that matter most are visible.
- Every assumption has a name, definition, unit, default, range, type (public fact, analyst assumption, modelling heuristic) and basis in the register on page 7.

**Validation and uncertainty** (Economics & Scenarios page, plus the Decision Brief):

- **Calculation audit**: every number from input to NPV listed step by step, with its formula, the values substituted, its unit and whether it is a public fact, an analyst assumption, a
  modelling heuristic or a calculation from earlier rows. Downloadable as CSV and included in the Excel appendix. Tests recompute the whole chain from the trail's own values.
- **Feasibility audit**: for each use case, the weight, level used, whether it was assessed or a placeholder, evidence confidence and sources behind each point of the feasibility rating.
- **Model checks**: reasonableness checks (released time as a share of staff, benefit-to-cost ratio, share of benefit that is non-cash, headroom against public evidence, feasibility resting on
  placeholders, and for JPMorgan Chase the implied cloud spend against its reported 2025 technology budget). They flag results to review; they do not prove the model right.
- **Break-even**: for the biggest drivers, the value at which NPV crosses zero with everything else fixed.
- **Uncertainty**: a seeded Monte Carlo (1,000 draws, reproducible) varies every assumption together, each ±30% around its current value (headroom across its evidence-based range), and reports
  P10 / median / P90 NPV, the probability that NPV is positive, and how often each opportunity ranks first or in the top three. The ranges are analyst-set, assumptions are drawn
  independently, and the result is a stress test of the assumptions, not a statistical confidence interval or a forecast.
- **Score traceability** (page 7): every capability level with its confidence, strength, direct and context-only sources, and why it is not higher.

## 9. Prioritisation methodology

Four scores out of 100, combined with user-editable weights that are normalised to 100% (all-zero weights restore the defaults and show a message):

- **Value**: NPV (selected basis) relative to the best positive NPV; zero or negative NPV scores 0 and is flagged.
- **Feasibility**: fit between assessed capability levels and what the use case needs; unassessed dimensions use a placeholder level, and a range is shown.
- **Risk**: 100 × (5 − effective risk) / 4, where effective risk = inherent risk − 0.5 × (governance level − 3); no mitigation credit without an assessed governance level.
- **Speed**: 100 × (1 − months to first value / 24).

The ranking is decision support. The app shows what drives each rank, the rank under alternative weightings and a note when a negative-NPV option outranks a positive-NPV one.

## 10. Roadmap methodology

A **rules-based planning heuristic, not an optimised or validated schedule**, built as an explicit **dependency graph** rather than a ranked list:

1. Only positive-NPV opportunities are scheduled; others are held for re-testing with their biggest value driver named.
2. Each use case lists the capability levels it needs. A requirement is *met*, a *gap* (assessed below the level) or *unknown* (not assessed). A gap creates a **foundation** task
   (3 months plus 3 per level of gap); unknown creates a 2-month **validation** task. A use case cannot start before those finish.
3. High-risk use cases (effective risk ≥ 3.5) pass a one-month **governance gate**.
4. A cap on parallel pilots (default 2, adjustable) is applied in priority order. When it delays a pilot, the graph records a **pilot-capacity** dependency on the pilot it waited for.
5. Scale follows its pilot.
6. Optional **planning dependencies** between use cases (for example, agent assist reuses the knowledge-assistant retrieval layer) can be switched on. They are planning assumptions about reuse,
   not findings about any organisation, are off by default, and are ignored if the predecessor is already evidenced live at scale or is not scheduled.

Every task has an ID, duration and typed predecessors. A **forward pass** gives earliest dates; a **backward pass** gives the latest dates that do not delay the end, so each task has
**slack** and tasks with zero slack form the **critical path**. Slack is relative to this schedule and its resource assumptions. A **what-if tool** slips any task by 1-12 months and recomputes dates
through the same graph (the end date moves by exactly the slip in excess of slack), with an indicative **value deferred** figure (scale-start shift × steady-state monthly net benefit; timing, not value lost).

A traceability table links each maturity finding to the resulting roadmap action. Owners, dependencies, risks and success measures are shown per workstream, and the workbook carries the plan with
slack and critical flags as live formulas.

## 11. Data sources and evidence limitations

- 34 sources (filings, company pages, trade press, analyst write-ups, vendor case studies, data aggregators) are listed in the app with type, origin group, publication date where verifiable, access date and
  **review status**: read in full, partly read, or known only from a search-result summary. Primary documents were read where reachable.
- [docs/verification_log.md](docs/verification_log.md) records what a verification pass confirmed, what it corrected (for example Capital One's headcount, an Ally cloud claim that could not be traced, and
  a governance level) and what is still open.
- Several sources are vendor- or company-authored and can be promotional. Many articles have no verifiable publication date, and that is flagged rather than guessed.
- Sources that report the same announcement are not treated as independent corroboration.
- Claims that could not be traced to a page that was read are context only and flagged "verify"; they are not used to award a level.
- Ally's and Lloyds' headcounts are not verified against primary documents. Ally's 10-K could be read only in part and its PDF copy was blocked.

## 12. Key assumptions and caveats

- **Operating volumes** (tickets, documents, cloud spend, contact-centre staff, adoption, time saved) and **unit costs** are analyst placeholders, not company data.
- Cloud spend per employee strongly drives the cloud-cost opportunity. It is a placeholder, so validate it first.
- **Loaded labour cost**: $55 per hour for every organisation, an analyst judgement bracketed by BLS figures for June 2026: $46.89 per hour worked for all private industry and $73.92 for finance and insurance.
  The sector average includes senior and specialist roles, so a lower figure is used for operations-type staff. Replace it with the organisation's own cost.
- **No currency conversion**: no current sourced UK financial-sector labour cost (the ONS series was discontinued; its last figure is from 2020) and no verified GBP/USD rate were available. Lloyds therefore uses the same USD placeholders as the US organisations, and its absolute values are indicative only.
- Capital One's technology evidence dates from 2021; Lloyds' evidence leans on a vendor announcement.
- Results show relative order and order of magnitude, not forecasts.

## 13. Application architecture

```
app.py                Streamlit interface (seven pages)
core/data.py          sources, organisations, evidence, rubric, use cases
core/assumptions.py   assumption registry (definition, unit, default, range, type, basis), scenarios, headroom priors
core/evidence.py      evidence confidence scoring
core/model.py         maturity aggregation, feasibility, value model, sensitivity, prioritisation
core/roadmap.py       delivery sequence as a dependency graph: critical path, slack, what-if slips
core/audit.py         calculation trail, feasibility audit, score traceability, model sanity checks
core/uncertainty.py   seeded Monte Carlo, rank stability, break-even analysis
core/export.py        Excel appendix built from the same configuration as the screen
tests/                pytest suite (data integrity, evidence, maturity, feasibility, value model, audit trail, uncertainty, ranking, roadmap and dependency graph, export, app smoke)
```

Application logic is separate from the UI. The UI and the Excel export both consume one `Config` object, so the exported workbook uses the same employee scope, assumptions, scenario and weights as the screen.

## 14. Installation and execution

```bash
pip install -r requirements.txt
streamlit run app.py
```

Run the tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The Excel appendix is downloaded from the sidebar. Its totals, NPV, ROI and priority scores are live formulas, and a Reconciliation sheet compares them with the application.

## 15. Independent project and non-endorsement disclaimer

TechValue Lens is an independent portfolio case study that uses public information. Capital One, JPMorgan Chase, Ally Financial and Lloyds Banking Group have not reviewed,
validated or endorsed it, and nothing here reflects their internal data, systems or views. Capability levels are analyst judgements. Financial figures are modelled estimates, not
company-reported results or predictions. Company names are used only to identify publicly reported information.
