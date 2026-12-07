"""Reference data for TechValue Lens: sources, organisations, evidence, rubric and use cases.

Principles
- Scores are integers on the 1-5 rubric, or None ("Not assessed: insufficient public evidence").
- A dimension is only scored when at least one DIRECT evidence item supports it.
- Absence of public evidence is never treated as absence of capability.
- Publication dates are recorded only where they could be read from the source or its URL.
"""

SEARCH_DATE = "2026-12-06"       # sources first found through search-result summaries
ASSESSMENT_DATE = "2026-12-07"   # latest verification pass: primary documents read where reachable
NOT_ASSESSED = "Not assessed: insufficient public evidence"

DIMENSIONS = [
    ("tech", "Technology & Cloud"),
    ("data", "Data Foundations"),
    ("ai", "AI Capability"),
    ("gov", "Governance & Risk"),
    ("talent", "Talent & Skills"),
    ("opmodel", "Operating Model"),
    ("adoption", "Adoption & Change"),
]
DIM_KEYS = [k for k, _ in DIMENSIONS]
DIM_LABEL = dict(DIMENSIONS)

LEVELS = {1: "Ad hoc", 2: "Developing", 3: "Defined", 4: "Managed", 5: "Leading"}

RUBRIC = {
    "tech": ["Mostly legacy on-premises systems; cloud use is isolated.",
             "Cloud pilots exist; integration between legacy and cloud is manual.",
             "Cloud strategy defined; a meaningful share of workloads migrated.",
             "Most workloads cloud-enabled; APIs and platforms reused across teams.",
             "Cloud-native estate; data centres exited; platform engineering at scale."],
    "data": ["Data siloed; no ownership or quality measures.",
             "Some data catalogues; quality handled project by project.",
             "Enterprise data standards and owners defined for key domains.",
             "Governed data products; quality monitored; access controlled.",
             "Real-time, governed data products widely reused for AI."],
    "ai": ["No production AI; experiments only.",
           "A few isolated models or pilots.",
           "Several production use cases with a repeatable build process.",
           "Shared AI platform; many use cases in production, measured.",
           "AI embedded in core products and operations; multi-model, agentic."],
    "gov": ["No AI-specific policy; usage unmanaged or banned.",
            "Basic policy; reviews are ad hoc.",
            "Defined AI/model-risk framework with named owners.",
            "Controls built into delivery (design-time and runtime); human oversight.",
            "Continuous monitoring, auditability and regulator-ready evidence."],
    "talent": ["Few data/AI specialists; heavy vendor reliance.",
               "Small central team; skills uneven.",
               "Dedicated data/AI teams in key units.",
               "Large AI/data community with career paths and reskilling.",
               "Deep AI bench; attracts top talent; broad AI literacy."],
    "opmodel": ["Initiatives run by individual teams with no coordination.",
                "Informal centre of excellence.",
                "Central AI/data team plus business sponsors.",
                "Shared platform; business units build on common services.",
                "Product-led model; federated delivery with clear funding and KPIs."],
    "adoption": ["Little user uptake; tools unused or blocked.",
                 "Pilot users only; low awareness.",
                 "Tools rolled out to selected groups with training.",
                 "Broad access; usage and value tracked.",
                 "Daily use at scale; adoption drives redesigned processes."],
}

# ------------------------------------------------------------------ sources
# kind: filing | company | press | analyst | vendor | tertiary
# origin: the underlying announcement or story. Sources sharing an origin are NOT independent corroboration.
# published: ISO date, 'YYYY-MM' or 'YYYY' where verifiable from the source/URL; otherwise None.


REVIEW_LABEL = {"full": "full text read", "partial": "partly read", "summary": "search summary only"}


def _s(title, url, kind, origin, published=None, note="", review="summary"):
    """review: 'full' (whole page read), 'partial' (part of the document read) or 'summary' (search-result summary only).
    Sources read in the verification pass carry that pass's date as their access date."""
    return {"title": title, "url": url, "kind": kind, "origin": origin, "published": published,
            "accessed": SEARCH_DATE if review == "summary" else ASSESSMENT_DATE, "review": review, "note": note}


SOURCES = {
    "S1": _s("AWS case study: Capital One all in on AWS", "https://aws.amazon.com/de/solutions/case-studies/capital-one-all-in-on-aws/",
             "vendor", "cof-aws-migration", None, "Vendor-authored; promotional. Page not read; the 'eight data centres' figure comes from a search summary and is unverified."),
    "S2": _s("Diginomica: Capital One closes its data centres and goes all-in on AWS", "https://diginomica.com/capital-one-closes-its-data-centres-and-goes-all-aws",
             "press", "cof-aws-migration", "2021-01-12", "Read in full. Says the bank exited all data centres and runs fully on AWS, and that it rebuilt 80% of applications as cloud native (article's own narration, not attributed to a named person). No data-centre count is given.", "full"),
    "S3": _s("AWS Industries blog: Capital One using AWS machine learning at scale", "https://aws.amazon.com/blogs/industries/see-how-capital-one-is-using-aws-machine-learning-at-scale-to-transform-banking-and-payments",
             "vendor", "aws-blog-ml", None, "Vendor-authored; promotional."),
    "S4": _s("Euromoney: Prem Natarajan on Capital One's AI stairway to heaven", "https://www.euromoney.com/article/2eh2s01l11023kmxtleyo/fintech/prem-natarajan-on-capital-ones-ai-stairway-to-heaven/",
             "press", "cof-exec-statements", None, "Interview; reports executive's own statements."),
    "S5": _s("TWIML AI Podcast: How Capital One delivers multi-agent systems", "https://twimlai.com/go/765",
             "press", "cof-exec-statements", None, "Podcast interview with a Capital One director; company statements."),
    "S6": _s("VentureBeat: Why Capital One built its multi-agent AI platform around open-weight models", "https://venturebeat.com/ai/why-capital-one-built-its-multi-agent-ai-platform-around-open-weight-models/",
             "company", "cof-exec-statements", None, "Labelled 'Presented by Capital One' in search results, so treated as company-authored. Not read."),
    "S7": _s("Capital One: Eno intelligent assistant", "https://www.capitalone.com/learn-grow/tech-innovation/eno-chatbot-banking-conversations-next-level/",
             "company", "cof-corporate-web", None, "Company marketing page."),
    "S8": _s("Capital One Tech: agentic AI for car buying", "https://www.capitalone.com/tech/ai/future-of-ai-car-dealerships-shopping/",
             "company", "cof-corporate-web", None, "Company technology blog."),
    "S9": _s("JPMorgan Chase 2024 Annual Report: COO letter", "https://www.jpmorganchase.com/ir/annual-report/2024/ar-ceo-letter-jennifer-piepszak",
             "filing", "jpm-annual-report-2024", "2025-04-07", "Primary document, read in full. Date shown on the page. Confirms LLM Suite access for 200,000+ colleagues, a 'controlled environment', and business units building use cases. Contains no AI-specific governance or model-risk statement and no LLM Suite usage rate.", "full"),
    "S10": _s("NBC News: JPMorgan gives employees an AI assistant", "https://www.nbcnews.com/business/business-news/jpmorgan-chase-giving-employees-an-ai-assistant-powered-chatgpt-maker-ope-rcna166045",
              "press", "jpm-llm-suite-launch", None, "News report of the internal launch."),
    "S11": _s("Constellation Research: JPMorgan Chase's IT and AI bets", "https://www.constellationr.com/insights/news/jpmorgan-chases-it-ai-bets-where-returns-are",
              "analyst", "jpm-investor-day-2025", None, "Analyst write-up of investor-day remarks."),
    "S12": _s("GuruFocus: JPMorgan $18B tech spend for 2025", "https://www.gurufocus.com/news/2875894/jpmorgan-big-move-18-billion-tech-spend-signals-ai-push-for-2025",
              "press", "jpm-investor-day-2025", None, "Financial news summary of investor-day remarks."),
    "S13": _s("Fortune: JPMorgan chatbot 'research analyst' on LLM Suite", "https://fortune.com/2024/07/26/jpmorgan-chatbot-research-analyst-llm-suite-openai-chatgpt-asset-wealth-managemnet-jamie-dimon/",
              "press", "jpm-llm-suite-launch", "2024-07-26", "Date read from URL."),
    "S14": _s("Ally Financial Form 10-K FY2024 (SEC EDGAR)", "https://www.sec.gov/Archives/edgar/data/40729/000004072925000006/ally-20241231.htm",
              "filing", "ally-10k-2024", "2025-02-19", "Primary document. Only the cover, glossary and start of Item 1 could be read; the Human Capital and risk sections were not reached, and the PDF copy was blocked. Statements about the risk framework come from search summaries and are unconfirmed.", "partial"),
    "S15": _s("Ally press release: launches proprietary enterprise AI platform", "https://media.ally.com/2023-09-19-Ally-launches-proprietary,-enterprise-AI-platform",
              "company", "ally-pr-2023", "2023-09-19", "Read in full. Describes Ally.ai as proprietary and cloud-based, built by the in-house team on Azure OpenAI Service; about 82% of call summaries needed no human edit.", "full"),
    "S16": _s("Microsoft customer story: Ally on Azure", "https://www.microsoft.com/en/customers/story/1715820133841482699-ally-azure-banking-en-united-states",
              "vendor", "ally-msft-case", "2023-12-21", "Read in full. Vendor-authored; promotional. Accuracy over 85%, post-call effort down 30%, more than 700 associates with access. Does not contain a share of applications in the cloud.", "full"),
    "S17": _s("Ally press release: rolls out proprietary AI platform enterprise-wide", "https://media.ally.com/2025-07-23-Ally-Financial-rolls-out-proprietary-AI-platform-enterprise-wide",
              "company", "ally-pr-2025", "2025-07-23", "Read in full. More than 10,000 employees with access; use cases in production; about 5 million calls helped; nearly a quarter of a million prompts; required GenAI risk and controls training before access.", "full"),
    "S18": _s("TechTarget: Ally's generative AI strategy eyes multiple LLMs, AI agents", "https://www.techtarget.com/it-strategy/feature/Allys-generative-AI-strategy-eyes-multiple-LLMs-AI-agents",
              "press", "ally-exec-interviews", "2024-04-17", "Read in full. Source of the statement that Ally banned employee GenAI use until governance controls existed, the AI playbook, the Bedrock vetting and the one-month experiment-then-whitepaper intake for employee ideas.", "full"),
    "S19": _s("American Banker: Ally's foray into generative AI", "https://www.americanbanker.com/news/ally-banks-foray-into-generative-ai-we-dont-want-to-stand-still",
              "press", "ally-exec-interviews", "2023-08-18", "Read in full. Does NOT contain the 'banned GenAI' statement (that is in S18). Gives the 2023 pilot-to-production timeline.", "full"),
    "S20": _s("Google Cloud press: Lloyds Banking Group accelerates AI innovation", "https://www.googlecloudpresscorner.com/2025-04-09-Lloyds-Banking-Group-Accelerates-AI-Innovation-with-Google-Cloud",
              "vendor", "lloyds-gcn25", "2025-04-09", "Read in full. Vendor press release. Over 80 new ML use cases, over 18 GenAI systems in production, over 300 data scientists and AI developers, 'consistent guardrails', model choice across third-party, open-source and Gemini models.", "full"),
    "S21": _s("American Banker: 'We want to enable the whole bank with AI' - Lloyds", "https://www.americanbanker.com/news/lloyds-bank-moves-forward-with-ai-using-google-technology",
              "press", "lloyds-gcn25", "2025-04-09", "Only the headline, standfirst and one quote were readable (likely paywalled). Claims attributed to it, such as human-in-the-loop and back-office-first deployment, could not be confirmed.", "partial"),
    "S22": _s("Bloomberg: Lloyds expects GBP 100M boost from AI spend in 2026", "https://www.bloomberg.com/news/articles/2026-01-29/lloyds-expects-100-million-boost-from-ai-spend-in-2026",
              "press", "lloyds-results-2026", "2026-01-29", "Date read from URL. Page not read; the 50 production use cases and GBP value figures come from a search summary and are unverified."),
    "S23": _s("Diginomica: Lloyds CEO on digital transformation", "https://diginomica.com/lloyds-banking-group-ceo-charlie-nunn-digital-transformation-lots-tech-successes-were-just",
              "press", "lloyds-results-2024", "2025-02-25", "Read in full. CEO says a knowledge tool is being rolled out to more than 10,000 frontline colleagues and that 800 AI models are live.", "full"),
    "S24": _s("Diginomica: Lloyds employee experience with ServiceNow generative AI", "https://diginomica.com/lloyds-banking-group-aims-transformed-employee-experience-using-servicenows-generative-ai-tools",
              "press", "lloyds-servicenow", None, "Reports a pilot of a vendor product. Not read."),
    "S25": _s("Google Cloud customer page: Lloyds Banking Group", "https://cloud.google.com/customers/lloydsbankinggroup",
              "vendor", "lloyds-gcn25", None, "Vendor case study; same announcement family as S20. Not read."),
    "S26": _s("Capital One Q4 2024 earnings release and financial supplement (SEC Ex-99.2)", "https://www.sec.gov/Archives/edgar/data/927628/000092762825000008/ex992q42024earningsrelease.htm",
              "filing", "cof-headcount", None, "Part of the page was read. Table 2 shows 'Employees (period-end, in thousands)': 52.6 for Q4 2024, 52.0 for Q4 2023. No filing date appears on the page.", "partial"),
    "S27": _s("Capital One 2024 climate report", "https://ecm.capitalone.com/WCM/stories/pdfs/2024-capital-one-climate-report.pdf",
              "company", "cof-headcount", None, "Text extracted from the PDF: 'Associates 52,600, as of Dec 31, 2024'.", "full"),
    "S28": _s("JPMorgan Chase 2024 financial highlights", "https://jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/financial-highlights-2024.pdf",
              "filing", "jpm-headcount", None, "Text extracted from the one-page PDF: Employees 317,233 (2024), 309,926 (2023), 293,723 (2022).", "full"),
    "S29": _s("Trading Economics: Ally employees", "https://tradingeconomics.com/ally:us:employees",
              "tertiary", "ally-headcount", None, "Third-party aggregator. Confirm against the 10-K human-capital section (S14)."),
    "S30": _s("Federal Reserve H.10 release dated 2024-12-30", "https://fraser.stlouisfed.org/files/docs/releases/h10/h10_20241230.pdf",
              "filing", "frb-h10", "2024-12-30", "Reviewed for a GBP conversion and NOT used. A search summary gave 1.2528 for 24 Dec 2024, but the year-end rows could not be read, so the rate is unverified."),
    "S31": _s("BLS Employer Costs for Employee Compensation, June 2026 (Table 4)", "https://www.bls.gov/news.release/ecec.t04.htm",
              "filing", "bls-ecec", "2026-09-09", "Read in full. Total compensation per hour worked in June 2026: finance and insurance $73.92 (wages $47.74, benefits $26.18); financial activities $66.05; all private industry $46.89.", "full"),
    "S32": _s("ONS Index of Labour Costs per Hour (served at the 'latest' URL)", "https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/bulletins/indexoflabourcostsperhourilch/latest",
              "filing", "ons-ilch", "2020-12-15", "Read in full. The page is the July-September 2020 bulletin (financial and insurance GBP 45.70 per hour). The series was discontinued in 2021 and replaced by average labour compensation per hour worked. Too old to use; NOT used in the model.", "full"),
    "S34": _s("Lloyds Banking Group 2024 results announcement (SEC Form 6-K)", "https://www.sec.gov/Archives/edgar/data/1160106/000165495425001688/a7749xapp.htm",
              "filing", "lloyds-results-2024", "2025-02-20", "Part of the document was read. Mentions a generative-AI centre of excellence of around 200 data scientists and engineers and a knowledge support tool being rolled out to 10,000 colleagues. No 2024 employee count was found in the portions read.", "partial"),
    "S33": _s("Macrotrends: Lloyds Banking Group number of employees", "https://www.macrotrends.net/stocks/charts/LYG/lloyds-banking-group/number-of-employees",
              "tertiary", "lloyds-headcount", None, "Aggregator reports 61,228 at end-2024; another aggregator (Statista) reports over 66,000. Unresolved."),
}

KIND_LABEL = {"filing": "Primary / official", "company": "Company-authored", "press": "Independent press",
              "analyst": "Analyst", "vendor": "Vendor-authored", "tertiary": "Third-party aggregator"}


def E(text, sources, relevance="direct", verify=False):
    """Evidence item. relevance: 'direct' supports scoring; 'indirect' is context only."""
    return {"text": text, "sources": sources, "relevance": relevance, "verify": verify}


def A(score, rationale, limits, evidence):
    return {"score": score, "rationale": rationale, "limits": limits, "evidence": evidence}


def NA(why, evidence=None):
    return {"score": None, "rationale": f"{NOT_ASSESSED}. {why}", "limits": "Needs direct evidence or internal data.",
            "evidence": evidence or []}


# ------------------------------------------------------------------ organisations
COMPANIES = {
    "Capital One": {
        "ticker": "COF (NYSE)", "hq": "McLean, Virginia, USA", "segment": "US consumer bank & card issuer",
        "currency": "USD",
        "employees": {"value": 52600, "as_of": "2024-12-31", "sources": ["S26", "S27"],
                      "status": "Company-reported: 52,600 at 31 Dec 2024 (climate report); earnings supplement shows 52.6 thousand. Verified"},
        "profile": "Technology-led US bank that exited its data centres and runs on AWS. Public evidence is strong on cloud, "
                   "customer-facing AI and governance language, and thin on data, talent and internal adoption.",
        "assessments": {
            "tech": A(5, "Both level-5 anchors are reported: data-centre exit and a largely cloud-native estate.",
                      "Reports are from 2021. Platform-engineering maturity and the current state were not verified.",
                      [E("Article (12 Jan 2021) states the bank exited all of its data centres and operates fully on AWS public cloud.", ["S2"]),
                       E("AWS case study reportedly says eight on-premises data centres were exited (search summary; page not read).", ["S1"], verify=True),
                       E("Article states the bank rebuilt 80% of its applications as cloud-native (its own narration, not attributed to a named person).", ["S2"])]),
            "data": NA("Only a vendor blog on cloud-scale data was found, which says little about governance or quality.",
                       [E("Vendor blog: cloud lets the company manage data at far larger scale and apply machine learning.", ["S3"], "indirect")]),
            "ai": A(4, "Shared platform and agentic systems in production.",
                    "Value measurement and AI embedded across core operations are not evidenced, so not level 5.",
                    [E("Eno is a text-based banking assistant available to customers.", ["S7"]),
                     E("Multi-agent platform built on open-weight (Llama) models customised with proprietary data.", ["S6"]),
                     E("Chat Concierge: multi-agent assistant for auto-dealer websites that can take actions such as scheduling appointments.", ["S8", "S4"])]),
            "gov": A(4, "Executives describe governance built into design and runtime, with guardrails across agent boundaries.",
                     "Self-described by company executives; no independent assurance or audit evidence reviewed.",
                     [E("Platform lead describes design-time and runtime governance, with guardrails across agent boundaries.", ["S5"]),
                      E("Executive says governance is built in during development; early agent actions deliberately low-consequence.", ["S4"])]),
            "talent": NA("No headcount or skills datapoint for data and AI staff was found.",
                          [E("A 2021 quote from a technology executive cites more than 11,000 technology associates (technology staff in general, not AI or data specialists).", ["S2"], "indirect")]),
            "opmodel": NA("A shared generative-AI platform is mentioned, but funding, ownership and business-unit delivery were not described.",
                          [E("Described as running an enterprise generative-AI platform shared across use cases.", ["S5"], "indirect")]),
            "adoption": NA("Customer reach is visible, but employee adoption is not quantified.",
                           [E("Eno is available to customers at scale (customer adoption, not employee usage).", ["S7"], "indirect")]),
        },
        "signals": {
            "uc1": ("none", "No internal knowledge-assistant rollout found in sources reviewed.", []),
            "uc2": ("adjacent", "Customer-facing assistant (Eno) exists; no agent-assist tool found.", ["S7"]),
            "uc3": ("none", "No document-extraction programme found in sources reviewed.", []),
            "uc4": ("none", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("none", "Cloud-native estate suggests large cloud spend; FinOps automation not found in sources reviewed.", ["S2"]),
        },
    },
    "JPMorgan Chase": {
        "ticker": "JPM (NYSE)", "hq": "New York, USA", "segment": "Global universal bank",
        "currency": "USD",
        "employees": {"value": 317233, "as_of": "2024-12-31", "sources": ["S28"],
                      "status": "Company-reported: 317,233 (2024 financial highlights, as printed). Verified"},
        "profile": "Largest US bank by assets with a very large technology budget. Public evidence centres on an enterprise-wide "
                   "employee AI assistant (LLM Suite) and the size of its AI workforce.",
        # public figures used only to sanity-check modelled volumes; never as model inputs
        "public_context": {"tech_budget_usd": 18_000_000_000, "year": 2025, "sources": ["S12", "S11"],
                           "note": "Planned 2025 technology spend of about $18B (CFO, investor day)."},
        "assessments": {
            "tech": NA("Technology spend is reported, but spend is not the same as cloud or platform maturity.",
                       [E("About $18B technology spend planned for 2025, up $1B (CFO, investor day).", ["S12", "S11"], "indirect"),
                        E("CFO: 'probably past the point of peak modernization spend'.", ["S11"], "indirect"),
                        E("Annual report letter cites a multi-cloud strategy and more than 6,000 applications, but no migration progress or workload share.", ["S9"], "indirect")]),
            "data": NA("No data-governance or data-platform datapoint was found.",
                       [E("Annual report letter mentions nearly an exabyte of data (scale only; no governance or quality information).", ["S9"], "indirect")]),
            "ai": A(4, "Enterprise-wide generative-AI platform in production, with multiple external models behind one portal.",
                    "Agentic or core-product AI use was not evidenced in sources reviewed, so not level 5.",
                    [E("LLM Suite launched to 200,000+ colleagues in 2024.", ["S9"]),
                     E("LLM Suite is a portal to external LLMs, launched with an OpenAI model.", ["S10", "S13"])]),
            "gov": A(2, "The platform is described as a controlled environment that protects customer and company data, which indicates basic controls.",
                     "The letter was read in full: it describes a controlled environment but no AI-specific policy, framework or model-risk statement. The firm's actual framework "
                     "may be more mature than public sources show. Level 3 would need a stated AI/model-risk framework with named owners.",
                     [E("LLM Suite described as a controlled environment that protects customer and company data.", ["S9"])]),
            "talent": A(4, "About 2,000 people reported as working on AI.",
                        "Single analyst-reported figure from investor-day remarks; it is not in the annual report letter, which says only that the firm employs more than 60,000 "
                        "technologists. Career paths and reskilling are not evidenced.",
                        [E("Investor-day reporting counts about 2,000 people working on AI.", ["S11"]),
                         E("Annual report letter: the firm employs more than 60,000 technologists (technology staff in general).", ["S9"], "indirect")]),
            "opmodel": A(4, "Business units develop their own use cases on a shared platform.",
                         "Funding model and benefit tracking not evidenced, so not level 5.",
                         [E("LLM Suite lets businesses across the enterprise develop their own use cases on a shared platform.", ["S9"])]),
            "adoption": A(3, "Broad access is evidenced (200,000+ colleagues).",
                          "Access is not usage. The letter gives no LLM Suite usage rate; it reports productivity gains of up to 10-20% from AI coding assistants, "
                          "which is value evidence for one use only. Not level 4.",
                          [E("200,000+ colleagues have access to LLM Suite.", ["S9"]),
                           E("Software engineers report up to 10-20% productivity gains from AI coding assistant tools.", ["S9"])]),
        },
        "signals": {
            "uc1": ("live", "LLM Suite employee assistant available to 200,000+ colleagues.", ["S9"]),
            "uc2": ("none", "No agent-assist programme found in sources reviewed.", []),
            "uc3": ("adjacent", "Reported everyday uses include summarising lengthy documents.", ["S10"]),
            "uc4": ("none", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("none", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
    "Ally Financial": {
        "ticker": "ALLY (NYSE)", "hq": "Detroit, Michigan, USA", "segment": "US digital direct bank (mid-sized)",
        "currency": "USD",
        "employees": {"value": 10700, "as_of": "2024-12-31", "sources": ["S29"],
                      "status": "Third-party aggregator (10.7 thousand). Not confirmed: the 10-K Human Capital section could not be reached and the 10-K PDF was blocked"},
        "profile": "Mid-sized digital bank with a proprietary AI platform (Ally.ai). Public material shows a staged rollout with "
                   "governance introduced before wide use.",
        "assessments": {
            "tech": NA("A search summary reported that more than two-thirds of applications are cloud-enabled, but none of the five pages read (S15-S19) contains that "
                       "figure, so it is not used. The evidence found describes the Ally.ai platform only.",
                       [E("Ally.ai is described as a proprietary, cloud-based platform built on dedicated cloud infrastructure with a private network.", ["S15"], "indirect"),
                        E("10-K: digital direct bank that invests in cloud-based services and AI (search summary; section not read).", ["S14"], "indirect")]),
            "data": NA("The 10-K lists data risk as a category, which does not show data-foundation maturity.",
                       [E("10-K risk framework includes IT, cyber-security and data risk categories.", ["S14"], "indirect")]),
            "ai": A(3, "Proprietary platform live and rolled out enterprise-wide; multiple LLMs in use.",
                    "The number of production use cases and measured value are not stated, so not level 4. "
                    "Bedrock and agent plans are described as intentions.",
                    [E("Ally.ai launched Sep 2023 as a proprietary, cloud-based enterprise AI platform built by the in-house team on Azure OpenAI Service.", ["S15"]),
                     E("Apr 2024: vendor-agnostic platform intended to offer multiple LLMs; Amazon Bedrock being vetted (three to four month approval) and agents to be explored.", ["S18"]),
                     E("Jul 2025: more than 10,000 employees have access; specific GenAI use cases moved into production; call summarisation helped serve about 5 million customer calls.", ["S17"])]),
            "gov": A(3, "Employee GenAI use was held back until controls existed, and there is an AI playbook, an approval process for new models and required risk and controls training before access.",
                     "A model-risk function is evidenced only by 10-K glossary terms (the document was partly read); named owners and a formal framework are not confirmed. "
                     "Controls built into delivery and continuous monitoring are not evidenced, so not level 4.",
                     [E("Banned employee use of GenAI when it first emerged until governance controls were established; AI playbook; new-model approval process of about three to four months.", ["S18"]),
                      E("Employees must take GenAI risk and controls training before getting access.", ["S17"]),
                      E("10-K glossary defines model risk management, a model validation group and an Enterprise Risk Management Committee.", ["S14"])]),
            "talent": NA("No datapoint on data and AI staffing was found."),
            "opmodel": A(4, "A shared platform is rolled out enterprise-wide, and employees propose and trial use cases on it through a governed intake with a technology-and-business working group.",
                         "Funding model, benefit tracking and business-owned delivery are not evidenced, so not level 5. The intake process comes from a single April 2024 interview.",
                         [E("Platform rolled out enterprise-wide to more than 10,000 employees (Jul 2025).", ["S17"]),
                          E("Employees with an idea are given a month to experiment, then submit a whitepaper; a working group of technology and business staff prioritises use cases.", ["S18"])]),
            "adoption": A(4, "Access for more than 10,000 employees, with reported usage (nearly a quarter of a million prompts), training and a value indicator (about 5 million calls helped).",
                          "Figures are company and vendor statements covering different periods (for example 2,200 employees trained in the first 18 months, then 10,000+ with access). "
                          "An active-user rate is not given, so not level 5.",
                          [E("Jul 2025: more than 10,000 employees have access; nearly a quarter of a million prompts submitted; call summarisation helped serve about 5 million customer calls; "
                             "GenAI risk training required before access.", ["S17"]),
                           E("Dec 2023: more than 700 associates with access to call summaries; post-call effort down 30% and accuracy over 85% (vendor case study).", ["S16"])]),
        },
        "signals": {
            "uc1": ("adjacent", "Ally.ai available to more than 10,000 employees for everyday tasks; nearly a quarter of a million prompts (Jul 2025).", ["S17"]),
            "uc2": ("live", "Call summarisation has been in production since 2023 and helped serve about 5 million customer calls (Jul 2025 release).", ["S17", "S16"]),
            "uc3": ("none", "No document-extraction programme found in sources reviewed.", []),
            "uc4": ("none", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("none", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
    "Lloyds Banking Group": {
        "ticker": "LLOY (LSE)", "hq": "London, UK", "segment": "UK retail & commercial bank",
        "currency": "GBP",
        "employees": {"value": 61000, "as_of": "2024-12-31", "sources": ["S33"],
                      "status": "Unresolved: aggregator reports 61,228; another reports over 66,000; not found in the 2024 results announcement portions read. Verify in the annual report"},
        "profile": "Large UK bank scaling generative AI on Google Cloud, starting with back-office and human-in-the-loop use cases "
                   "and publicly reporting value. Much of the evidence comes from the cloud vendor's announcement.",
        "assessments": {
            "tech": NA("The evidence concerns the AI platform only, not the wider estate.",
                       [E("ML and GenAI platform migrated to Google Cloud Vertex AI in 2024.", ["S20", "S25"], "indirect"),
                        E("15 modelling systems, comprising hundreds of models, were migrated from on-premise infrastructure to the new platform.", ["S20"], "indirect")]),
            "data": NA("No data-governance or data-platform datapoint was found."),
            "ai": A(4, "Dozens of ML and GenAI systems in production, with publicly reported financial value.",
                    "Embedded AI across core products and agentic use at scale are not yet evidenced, so not level 5.",
                    [E("Apr 2025: over 80 new ML use cases and over 18 GenAI systems in production, with 12 more expected by end of June.", ["S20"]),
                     E("Feb 2025: CEO says 800 AI models are live supporting colleagues and customers.", ["S23"]),
                     E("Jan 2026 (search summary; page not read): 50 GenAI use cases scaled to production; GBP 50M value in 2025 and GBP 100M expected in 2026.", ["S22"], "indirect", verify=True)]),
            "gov": A(3, "The platform provides consistent guardrails for data scientists and AI developers.",
                     "The human-in-the-loop and back-office-first approach attributed to American Banker could not be confirmed because the article body was not readable. "
                     "A formal framework, design-time controls and monitoring are not evidenced, so not level 4.",
                     [E("Group Chief Data and Analytics Officer: the platform gives data scientists and AI developers access to genAI solutions 'with consistent guardrails'.", ["S20"]),
                      E("Reported (search summary; article body not readable): initial use cases were back-office or had a human in the loop.", ["S21"], "indirect")]),
            "talent": A(4, "More than 300 data scientists and AI developers use a shared platform, and a generative-AI centre of excellence of around 200 specialists is described.",
                        "The two figures use different definitions and dates. Career paths and reskilling are not evidenced, so not level 5.",
                        [E("Apr 2025: over 300 data scientists and AI developers across the Group use the platform.", ["S20"]),
                         E("Feb 2025 results: a generative-AI centre of excellence of around 200 data scientists and engineers.", ["S34"])]),
            "opmodel": A(4, "A shared platform used across the Group, with flexibility to use third-party, open-source and Gemini models, supported by a central generative-AI centre of excellence.",
                         "Funding model and business ownership are not evidenced, so not level 5.",
                         [E("Platform is used across the Group and supports third-party, open-source and Google models.", ["S20"]),
                          E("Central generative-AI centre of excellence (supports a central team; does not by itself show business units building on the platform).", ["S34"], "indirect")]),
            "adoption": A(3, "A knowledge tool is being rolled out to more than 10,000 frontline colleagues.",
                          "The rollout is in progress and covers a subset of staff; usage and value tracking are not evidenced, so not level 4.",
                          [E("Feb 2025: CEO says a knowledge management tool is being rolled out to more than 10,000 frontline colleagues.", ["S23"]),
                           E("Feb 2025 results: knowledge support tool currently being rolled out to 10,000 colleagues.", ["S34"])]),
        },
        "signals": {
            "uc1": ("pilot", "Knowledge tool being rolled out to more than 10,000 frontline colleagues (Feb 2025; rollout in progress).", ["S23", "S34"]),
            "uc2": ("adjacent", "Agentic AI for customer interactions in prototype (customer-facing).", ["S20"]),
            "uc3": ("adjacent", "Search summaries report claims and underwriting use cases (unconfirmed in the pages read).", ["S20"]),
            "uc4": ("adjacent", "ServiceNow Now Assist virtual agent piloted for employee (HR) requests.", ["S24"]),
            "uc5": ("none", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
}

SIGNAL_STATUS = {
    "live": "Live at scale (evidenced)",
    "pilot": "Live / pilot (evidenced)",
    "adjacent": "Adjacent activity (evidenced)",
    "none": "No evidence identified in sources reviewed",
}

# ------------------------------------------------------------------ use cases
# requires: minimum capability level each dimension should have before the use case can proceed safely
USE_CASES = {
    "uc1": {
        "name": "Internal knowledge assistant", "short": "Knowledge assistant",
        "lever": "Reduce time spent searching policies, procedures and internal documents.",
        "risks": "Document quality, access controls, privacy, hallucination risk, adoption.",
        "owner": "COO / Head of Operations (business); CIO (platform)",
        "kpis": "Hours saved per user per week; answer accuracy; weekly active users",
        "inherent_risk": 3.0, "months_to_value": 6,
        "fit": {"data": .25, "gov": .20, "ai": .15, "tech": .10, "adoption": .20, "talent": .05, "opmodel": .05},
        "requires": {"data": 3, "gov": 3},
        "depends": "Document clean-up and permissions; approved AI usage policy",
    },
    "uc2": {
        "name": "Customer-support agent assist", "short": "Agent assist",
        "lever": "Reduce after-call work and improve response consistency.",
        "risks": "Human review, integration, quality, escalation and customer-data handling.",
        "owner": "Head of Customer Operations",
        "kpis": "After-call work minutes; first-contact resolution; QA score",
        "inherent_risk": 3.5, "months_to_value": 9,
        "fit": {"tech": .20, "ai": .15, "adoption": .25, "gov": .15, "data": .10, "opmodel": .10, "talent": .05},
        "requires": {"tech": 3, "gov": 3, "adoption": 3},
        "depends": "Telephony/CRM integration; human-review process",
    },
    "uc3": {
        "name": "Document intake and extraction", "short": "Document extraction",
        "lever": "Reduce manual classification and data-entry work.",
        "risks": "Accuracy by document type, exception rates, auditability, PII exposure.",
        "owner": "Head of Operations; Chief Data Officer",
        "kpis": "Straight-through rate; extraction accuracy by document type; cost per document",
        "inherent_risk": 4.0, "months_to_value": 12,
        "fit": {"data": .30, "ai": .20, "tech": .15, "gov": .20, "opmodel": .05, "talent": .05, "adoption": .05},
        "requires": {"data": 3, "gov": 3, "tech": 3},
        "depends": "Document taxonomy; PII controls; exception-handling workflow",
    },
    "uc4": {
        "name": "IT service-desk triage", "short": "Service-desk triage",
        "lever": "Improve routing and shorten resolution time.",
        "risks": "Ticket taxonomy, system integration, security and change adoption.",
        "owner": "CIO / Head of IT Service Management",
        "kpis": "Mean time to resolve; first-touch routing accuracy; tickets auto-resolved",
        "inherent_risk": 2.0, "months_to_value": 4,
        "fit": {"tech": .25, "data": .20, "adoption": .20, "opmodel": .15, "ai": .10, "gov": .05, "talent": .05},
        "requires": {"tech": 3, "data": 3},
        "depends": "Clean ticket taxonomy; ITSM tool integration",
    },
    "uc5": {
        "name": "Cloud cost anomaly & rightsizing", "short": "Cloud cost optimisation",
        "lever": "Reduce waste and improve infrastructure cost visibility.",
        "risks": "Workload criticality, performance/SLA constraints, approval gates, false positives.",
        "owner": "CIO / Head of Cloud Engineering (FinOps)",
        "kpis": "Cloud spend avoided; anomalies resolved; % spend tagged to owners",
        "inherent_risk": 2.5, "months_to_value": 5,
        "fit": {"tech": .35, "data": .20, "opmodel": .20, "gov": .10, "talent": .10, "ai": .025, "adoption": .025},
        "requires": {"tech": 3, "opmodel": 3},
        "depends": "Resource tagging; SLA-aware approval gates",
    },
}
