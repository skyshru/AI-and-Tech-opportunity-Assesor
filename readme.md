# Enterprise Tech & AI Opportunity Assessment

An interactive consulting-style web app that diagnoses technology/AI maturity for four real, publicly listed
financial-services firms (Capital One, JPMorgan Chase, Ally Financial, Lloyds Banking Group), sizes five AI and
technology opportunities, ranks them with an explainable model, and sequences a roadmap.

Independent analysis based on public sources. Maturity scores are analyst judgements; dollar values are modelled
estimates, not company-reported figures.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

## What is in the app

| Page | What it answers |
|---|---|
| 1 Executive summary | The recommendation, headline numbers, and whether the ranking survives different scenarios |
| 2 Maturity diagnostic | 7-dimension score with rubric, public evidence and confidence per score |
| 3 Use cases | The five use cases: lever, risks, owner, public signal, feasibility breakdown |
| 4 Value model | Editable drivers; 3-year benefit, cost, NPV, ROI, payback; Conservative / Base / Optimistic |
| 5 Prioritisation | Adjustable weights (value, feasibility, risk, speed), value-vs-feasibility matrix |
| 6 Roadmap | Foundation workstreams and waves with owners, dependencies, risks, success measures |
| 7 Evidence & method | Source list, how every number is computed, limits |

The sidebar button exports an Excel appendix (inputs, evidence, value model and priority score with live formulas).

## Layout

- `app.py` - Streamlit UI
- `core/data.py` - sources, company evidence and scores, rubric, use cases
- `core/model.py` - feasibility, value, prioritisation and roadmap logic (no UI code)
- `core/export.py` - Excel appendix

## Honest limits

- Scores are outside-in. Dimensions without a direct public datapoint are marked Low confidence.
- Headcount is rounded; volumes (tickets, documents, cloud spend, contact-centre staff) are modelled assumptions.
- Several sources are vendor case studies or press coverage; read primary filings before relying on any figure.
- Not a proprietary diagnostic of any consulting firm; no predictive accuracy claimed.
