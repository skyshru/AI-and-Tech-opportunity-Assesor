# Evidence verification log

Verification pass on 2026-12-07. Earlier work relied on search-result summaries. This pass read the primary and secondary pages
behind the most important claims, and recorded what was confirmed, what could not be found and what changed. Page text was treated as data.
A source's review status (full, partial, search summary only) is shown on the Sources tab of the app.

## Corrections made

| Item | Earlier | Found | Change |
|---|---|---|---|
| Capital One headcount | 76,000 (from memory) | 52,600 at 31 Dec 2024 (climate report text; earnings supplement table shows 52.6 thousand) | Corrected; marked verified |
| JPMorgan headcount | 317,233 (search summary) | 317,233 for 2024, 309,926 for 2023 (one-page financial highlights, text extracted) | Marked verified |
| Ally "more than two-thirds of applications cloud-enabled" | Used as evidence for Technology & Cloud (level 3) | Not present on any of the five pages read (S15-S19) | Removed; Ally Technology & Cloud is now **not assessed** |
| Ally "banned employee GenAI use until governance existed" | Cited to TechTarget and American Banker | Present in TechTarget (S18); **not** in the American Banker article (S19) | Attributed to S18 only |
| Ally operating model | Level 3 ("employee-generated use cases are a plan") | Present-tense process: employees get a month to experiment, submit a whitepaper, and a working group prioritises (S18) | Level 4 |
| Ally adoption | Level 3 | Over 10,000 employees with access, nearly a quarter of a million prompts, about 5 million calls helped, required risk training (S17) | Level 4 |
| Ally agent assist signal | Pilot | In production since 2023; about 5 million calls helped (S17) | Status: live |
| JPMorgan governance | Level 3 | The annual report letter, read in full, has no AI-specific policy, framework or model-risk statement; only a "controlled environment" | Level 2, with a note that the actual framework may be more mature |
| Lloyds knowledge tool | "Rolled out to 10,000+" (live at scale) | "Being rolled out to more than 10,000" (rollout in progress; S23 and the results announcement) | Status: pilot |
| Lloyds human-in-the-loop / back-office-first | Scored evidence for governance | American Banker body not readable; claim comes from a search summary | Context only; governance now rests on "consistent guardrails" (S20) |
| Lloyds 50 production use cases and GBP value | Scored evidence for AI capability | Bloomberg page not read | Context only, flagged for verification |
| Labour cost basis | $55 with context $44.67 (all-industry, Dec 2024) | BLS June 2026: finance and insurance $73.92, all private industry $46.89 | $55 kept as a judgement, now bracketed by both figures |
| Lloyds labour cost and FX | GBP 45.70 (ONS) converted at 1.2528 (Federal Reserve) | The ONS page is the Q3 2020 bulletin and the series was discontinued; the 2024 year-end FX rows could not be read | Both removed; Lloyds uses the same USD placeholder, no conversion |
| Source dates | Several guessed or from URLs | Read from pages: S2 12 Jan 2021, S16 21 Dec 2023, S18 17 Apr 2024, S19 18 Aug 2023, S23 25 Feb 2025, S21 9 Apr 2025 | Updated; S26 filing date not shown on the page, so left blank |

## Could not be verified (still open)

- **Ally headcount (10,700)**: aggregator only. The 10-K Human Capital section was not reached and the 10-K PDF returned HTTP 403.
- **Lloyds headcount (61,000)**: aggregators conflict (61,228 vs over 66,000). Not found in the 2024 results announcement portions read.
- **Ally 10-K statements** on the risk framework and ownership: only glossary terms (model risk management, model validation group, Enterprise Risk Management Committee) were read.
- **JPMorgan "about 2,000 people working on AI"** (S11): not in the annual report letter; remains a single analyst-reported figure.
- **JPMorgan $18B technology budget** (S11, S12) and **Capital One's AWS case study** (S1): not re-read.
- **Lloyds**: American Banker (S21) body, Bloomberg (S22), ServiceNow article (S24) and the Google customer page (S25) were not read.
- **Capital One "eight data centres"** (S1): the diginomica article gives no count.
- **Finance-sector labour cost for the roles in scope** and any current UK equivalent.
- **GBP/USD** for 2024: no verified rate; the model applies none.
