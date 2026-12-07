"""Reference data for TechValue Lens: sources, organisations, evidence, rubric and use cases.

Principles
- Scores are integers on the 1-5 rubric, or None ("Not assessed: insufficient public evidence").
- A dimension is only scored when at least one DIRECT evidence item supports it.
- Absence of public evidence is never treated as absence of capability.
- Publication dates are recorded only where they could be read from the source or its URL.
"""

ASSESSMENT_DATE = "2026-12-06"   # date sources were searched and summaries reviewed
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


def _s(title, url, kind, origin, published=None, note=""):
    return {"title": title, "url": url, "kind": kind, "origin": origin, "published": published,
            "accessed": ASSESSMENT_DATE, "full_text_reviewed": False, "note": note}


SOURCES = {
    "S1": _s("AWS case study: Capital One all in on AWS", "https://aws.amazon.com/de/solutions/case-studies/capital-one-all-in-on-aws/",
             "vendor", "cof-aws-migration", None, "Vendor-authored; promotional."),
    "S2": _s("Diginomica: Capital One closes its data centres and goes all-in on AWS", "https://diginomica.com/capital-one-closes-its-data-centres-and-goes-all-aws",
             "press", "cof-aws-migration", "2021-01", "Reporting of the migration announcement; may derive from company/AWS statements."),
    "S3": _s("AWS Industries blog: Capital One using AWS machine learning at scale", "https://aws.amazon.com/blogs/industries/see-how-capital-one-is-using-aws-machine-learning-at-scale-to-transform-banking-and-payments",
             "vendor", "aws-blog-ml", None, "Vendor-authored; promotional."),
    "S4": _s("Euromoney: Prem Natarajan on Capital One's AI stairway to heaven", "https://www.euromoney.com/article/2eh2s01l11023kmxtleyo/fintech/prem-natarajan-on-capital-ones-ai-stairway-to-heaven/",
             "press", "cof-exec-statements", None, "Interview; reports executive's own statements."),
    "S5": _s("TWIML AI Podcast: How Capital One delivers multi-agent systems", "https://twimlai.com/go/765",
             "press", "cof-exec-statements", None, "Podcast interview with a Capital One director; company statements."),
    "S6": _s("VentureBeat: Why Capital One built its multi-agent AI platform around open-weight models", "https://venturebeat.com/ai/why-capital-one-built-its-multi-agent-ai-platform-around-open-weight-models/",
             "company", "cof-exec-statements", None, "Labelled 'Presented by Capital One' in search results, so treated as company-authored."),
    "S7": _s("Capital One: Eno intelligent assistant", "https://www.capitalone.com/learn-grow/tech-innovation/eno-chatbot-banking-conversations-next-level/",
             "company", "cof-corporate-web", None, "Company marketing page."),
    "S8": _s("Capital One Tech: agentic AI for car buying", "https://www.capitalone.com/tech/ai/future-of-ai-car-dealerships-shopping/",
             "company", "cof-corporate-web", None, "Company technology blog."),
    "S9": _s("JPMorgan Chase 2024 Annual Report: COO letter", "https://www.jpmorganchase.com/ir/annual-report/2024/ar-ceo-letter-jennifer-piepszak",
             "filing", "jpm-annual-report-2024", "2025-04-07", "Primary document; page date as listed in search results."),
    "S10": _s("NBC News: JPMorgan gives employees an AI assistant", "https://www.nbcnews.com/business/business-news/jpmorgan-chase-giving-employees-an-ai-assistant-powered-chatgpt-maker-ope-rcna166045",
              "press", "jpm-llm-suite-launch", None, "News report of the internal launch."),
    "S11": _s("Constellation Research: JPMorgan Chase's IT and AI bets", "https://www.constellationr.com/insights/news/jpmorgan-chases-it-ai-bets-where-returns-are",
              "analyst", "jpm-investor-day-2025", None, "Analyst write-up of investor-day remarks."),
    "S12": _s("GuruFocus: JPMorgan $18B tech spend for 2025", "https://www.gurufocus.com/news/2875894/jpmorgan-big-move-18-billion-tech-spend-signals-ai-push-for-2025",
              "press", "jpm-investor-day-2025", None, "Financial news summary of investor-day remarks."),
    "S13": _s("Fortune: JPMorgan chatbot 'research analyst' on LLM Suite", "https://fortune.com/2024/07/26/jpmorgan-chatbot-research-analyst-llm-suite-openai-chatgpt-asset-wealth-managemnet-jamie-dimon/",
              "press", "jpm-llm-suite-launch", "2024-07-26", "Date read from URL."),
    "S14": _s("Ally Financial Form 10-K FY2024 (SEC EDGAR)", "https://www.sec.gov/Archives/edgar/data/40729/000004072925000006/ally-20241231.htm",
              "filing", "ally-10k-2024", "2025-02-19", "Primary document; filed 2025-02-19. Only search-result excerpts were reviewed."),
    "S15": _s("Ally press release: launches proprietary enterprise AI platform", "https://media.ally.com/2023-09-19-Ally-launches-proprietary,-enterprise-AI-platform",
              "company", "ally-pr-2023", "2023-09-19", "Date read from URL."),
    "S16": _s("Microsoft customer story: Ally on Azure", "https://www.microsoft.com/en/customers/story/1715820133841482699-ally-azure-banking-en-united-states",
              "vendor", "ally-msft-case", None, "Vendor-authored; promotional."),
    "S17": _s("Ally press release: rolls out proprietary AI platform enterprise-wide", "https://media.ally.com/2025-07-23-Ally-Financial-rolls-out-proprietary-AI-platform-enterprise-wide",
              "company", "ally-pr-2025", "2025-07-23", "Date read from URL."),
    "S18": _s("TechTarget: Ally's generative AI strategy eyes multiple LLMs, AI agents", "https://www.techtarget.com/it-strategy/feature/Allys-generative-AI-strategy-eyes-multiple-LLMs-AI-agents",
              "press", "ally-exec-interviews", "2024", "Year only, as described in search results."),
    "S19": _s("American Banker: Ally's foray into generative AI", "https://www.americanbanker.com/news/ally-banks-foray-into-generative-ai-we-dont-want-to-stand-still",
              "press", "ally-exec-interviews", None, "Reports executive statements."),
    "S20": _s("Google Cloud press: Lloyds Banking Group accelerates AI innovation", "https://www.googlecloudpresscorner.com/2025-04-09-Lloyds-Banking-Group-Accelerates-AI-Innovation-with-Google-Cloud",
              "vendor", "lloyds-gcn25", "2025-04-09", "Vendor press release; date read from URL."),
    "S21": _s("American Banker: 'We want to enable the whole bank with AI' - Lloyds", "https://www.americanbanker.com/news/lloyds-bank-moves-forward-with-ai-using-google-technology",
              "press", "lloyds-gcn25", None, "Reports Lloyds statements from the same announcement as S20."),
    "S22": _s("Bloomberg: Lloyds expects GBP 100M boost from AI spend in 2026", "https://www.bloomberg.com/news/articles/2026-01-29/lloyds-expects-100-million-boost-from-ai-spend-in-2026",
              "press", "lloyds-results-2026", "2026-01-29", "Date read from URL."),
    "S23": _s("Diginomica: Lloyds CEO on digital transformation", "https://diginomica.com/lloyds-banking-group-ceo-charlie-nunn-digital-transformation-lots-tech-successes-were-just",
              "press", "lloyds-ceo-remarks", None, "Reports CEO remarks."),
    "S24": _s("Diginomica: Lloyds employee experience with ServiceNow generative AI", "https://diginomica.com/lloyds-banking-group-aims-transformed-employee-experience-using-servicenows-generative-ai-tools",
              "press", "lloyds-servicenow", None, "Reports a pilot of a vendor product."),
    "S25": _s("Google Cloud customer page: Lloyds Banking Group", "https://cloud.google.com/customers/lloydsbankinggroup",
              "vendor", "lloyds-gcn25", None, "Vendor case study; same announcement family as S20."),
    "S26": _s("Capital One Q4 2024 earnings release and financial supplement (SEC Ex-99.2)", "https://www.sec.gov/Archives/edgar/data/927628/000092762825000008/ex992q42024earningsrelease.htm",
              "filing", "cof-headcount", "2025-01", "Period-end employees 52.6 thousand per search summary; confirm the table in the document."),
    "S27": _s("Capital One 2024 climate report", "https://ecm.capitalone.com/WCM/stories/pdfs/2024-capital-one-climate-report.pdf",
              "company", "cof-headcount", None, "Lists about 52,600 associates at 31 Dec 2024 per search summary."),
    "S28": _s("JPMorgan Chase 2024 financial highlights", "https://jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/financial-highlights-2024.pdf",
              "filing", "jpm-headcount", None, "Lists 317,233 employees for 2024 per search summary."),
    "S29": _s("Trading Economics: Ally employees", "https://tradingeconomics.com/ally:us:employees",
              "tertiary", "ally-headcount", None, "Third-party aggregator. Confirm against the 10-K human-capital section (S14)."),
    "S30": _s("Federal Reserve H.10 release dated 2024-12-30", "https://fraser.stlouisfed.org/files/docs/releases/h10/h10_20241230.pdf",
              "filing", "frb-h10", "2024-12-30", "Lists the UK pound rate of 1.2528 for 24 Dec 2024 per search summary."),
    "S31": _s("BLS Employer Costs for Employee Compensation, December 2024 release", "https://www.bls.gov/news.release/archives/ecec_03142025.htm",
              "filing", "bls-ecec", "2025-03-14", "Private-industry average $44.67 per hour worked (Dec 2024) per search summary; finance-sector series not retrieved."),
    "S32": _s("ONS Index of Labour Costs per Hour (latest bulletin)", "https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/bulletins/indexoflabourcostsperhourilch/latest",
              "filing", "ons-ilch", None, "Financial and insurance: GBP 45.70 per hour per search summary; reference period not confirmed."),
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
                      "status": "Company-reported (period-end employees, rounded)"},
        "profile": "Technology-led US bank that exited its data centres and runs on AWS. Public evidence is strong on cloud, "
                   "customer-facing AI and governance language, and thin on data, talent and internal adoption.",
        "assessments": {
            "tech": A(5, "Both level-5 anchors are reported: data-centre exit and a largely cloud-native estate.",
                      "Reports are from 2021. Platform-engineering maturity and the current state were not verified.",
                      [E("Reported as having closed all data centres and operating fully on AWS public cloud.", ["S2"]),
                       E("Case study states Capital One exited eight on-premises data centres by migrating to AWS.", ["S1"]),
                       E("About 80% of applications reported rebuilt as cloud-native.", ["S2"])]),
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
            "talent": NA("No headcount or skills datapoint for data and AI staff was found."),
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
                      "status": "Company-reported (annual report highlights)"},
        "profile": "Largest US bank by assets with a very large technology budget. Public evidence centres on an enterprise-wide "
                   "employee AI assistant (LLM Suite) and the size of its AI workforce.",
        "assessments": {
            "tech": NA("Technology spend is reported, but spend is not the same as cloud or platform maturity.",
                       [E("About $18B technology spend planned for 2025, up $1B (CFO, investor day).", ["S12", "S11"], "indirect"),
                        E("CFO: 'probably past the point of peak modernization spend'.", ["S11"], "indirect")]),
            "data": NA("No data-governance or data-platform datapoint was found."),
            "ai": A(4, "Enterprise-wide generative-AI platform in production, with multiple external models behind one portal.",
                    "Agentic or core-product AI use was not evidenced in sources reviewed, so not level 5.",
                    [E("LLM Suite launched to 200,000+ colleagues in 2024.", ["S9"]),
                     E("LLM Suite is a portal to external LLMs, launched with an OpenAI model.", ["S10", "S13"])]),
            "gov": A(3, "Platform framed as a controlled environment that protects customer and company data.",
                     "A control environment is described, but a formal AI/model-risk framework, oversight and monitoring are not evidenced.",
                     [E("LLM Suite described as a controlled environment that protects customer and company data.", ["S9"])]),
            "talent": A(4, "About 2,000 people reported as working on AI.",
                        "Single analyst-reported figure from investor-day remarks; career paths and reskilling not evidenced.",
                        [E("Investor-day reporting counts about 2,000 people working on AI.", ["S11"])]),
            "opmodel": A(4, "Business units develop their own use cases on a shared platform.",
                         "Funding model and benefit tracking not evidenced, so not level 5.",
                         [E("LLM Suite lets businesses across the enterprise develop their own use cases on a shared platform.", ["S9"])]),
            "adoption": A(3, "Broad access is evidenced (200,000+ colleagues).",
                          "Access is not usage. Tracking of usage and value is not evidenced, so not level 4.",
                          [E("200,000+ colleagues have access to LLM Suite.", ["S9"])]),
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
                      "status": "Third-party aggregator; confirm in the 10-K human-capital section"},
        "profile": "Mid-sized digital bank with a proprietary AI platform (Ally.ai). Public material shows a staged rollout with "
                   "governance introduced before wide use.",
        "assessments": {
            "tech": A(3, "A majority of applications are reported as cloud-enabled.",
                      "'Cloud-enabled' is not the same as migrated, and API/platform reuse is not evidenced, so not level 4. "
                      "The exact originating source of the two-thirds figure should be confirmed.",
                      [E("Reported that more than two-thirds of applications are cloud-enabled.", ["S16", "S18"], verify=True),
                       E("10-K: digital direct bank that invests in cloud-based services and AI.", ["S14"], "indirect")]),
            "data": NA("The 10-K lists data risk as a category, which does not show data-foundation maturity.",
                       [E("10-K risk framework includes IT, cyber-security and data risk categories.", ["S14"], "indirect")]),
            "ai": A(3, "Proprietary platform live and rolled out enterprise-wide; multiple LLMs in use.",
                    "The number of production use cases and measured value are not stated, so not level 4. "
                    "Bedrock and agent plans are described as intentions.",
                    [E("Ally.ai proprietary enterprise AI platform launched Sep 2023 on Azure OpenAI Service.", ["S15"]),
                     E("Multi-LLM strategy; preparing to adopt Amazon Bedrock and exploring agents (2024 article).", ["S18"]),
                     E("Jul 2025: platform rolled out enterprise-wide and use cases moved into production.", ["S17"])]),
            "gov": A(3, "A model-risk framework with named owners exists, and employee GenAI use was held back until controls were ready.",
                     "Controls built into delivery and continuous monitoring are not evidenced, so not level 4.",
                     [E("Initially banned employee use of GenAI until governance controls were set up.", ["S19", "S18"]),
                      E("10-K: risk framework includes model risk, led by the CRO, CCO and independent risk function.", ["S14"])]),
            "talent": NA("No datapoint on data and AI staffing was found."),
            "opmodel": A(3, "Central platform rolled out enterprise-wide.",
                         "Employee-generated use cases are described as a plan; funding and business-unit delivery are not evidenced, so not level 4.",
                         [E("Proprietary AI platform rolled out enterprise-wide.", ["S17"]),
                          E("Plans to cultivate employee-generated use cases.", ["S18"], "indirect")]),
            "adoption": A(3, "Enterprise-wide rollout with employees using the platform for everyday tasks.",
                          "Usage and value tracking are not evidenced, so not level 4.",
                          [E("Jul 2025: employees using generative AI to streamline everyday tasks after enterprise-wide rollout.", ["S17"]),
                           E("Contact-centre use case moved from pilot to production within about a month (2023); accuracy reported above 85%.", ["S16"], "indirect")]),
        },
        "signals": {
            "uc1": ("adjacent", "Ally.ai rolled out enterprise-wide to streamline everyday tasks.", ["S17"]),
            "uc2": ("pilot", "Contact-centre call transcription and summarisation moved from pilot to production (2023).", ["S16"]),
            "uc3": ("none", "No document-extraction programme found in sources reviewed.", []),
            "uc4": ("none", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("none", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
    "Lloyds Banking Group": {
        "ticker": "LLOY (LSE)", "hq": "London, UK", "segment": "UK retail & commercial bank",
        "currency": "GBP",
        "employees": {"value": 61000, "as_of": "2024-12-31", "sources": ["S33"],
                      "status": "Unresolved: aggregator reports 61,228; another reports over 66,000. Verify in the annual report"},
        "profile": "Large UK bank scaling generative AI on Google Cloud, starting with back-office and human-in-the-loop use cases "
                   "and publicly reporting value. Much of the evidence comes from the cloud vendor's announcement.",
        "assessments": {
            "tech": NA("The evidence concerns the AI platform only, not the wider estate.",
                       [E("ML and GenAI platform migrated to Google Cloud Vertex AI in 2024.", ["S20", "S25"], "indirect")]),
            "data": NA("No data-governance or data-platform datapoint was found."),
            "ai": A(4, "Dozens of ML and GenAI systems in production, with publicly reported financial value.",
                    "Embedded AI across core products and agentic use at scale are not yet evidenced, so not level 5.",
                    [E("More than 80 new ML use cases and 18+ GenAI systems in production (Apr 2025).", ["S20", "S21"]),
                     E("Reported 50 GenAI use cases scaled to production; GBP 50M value in 2025 and GBP 100M expected in 2026.", ["S22"])]),
            "gov": A(3, "Deliberately began with back-office or human-in-the-loop use cases.",
                     "This describes a risk posture. A formal framework, design-time controls and monitoring are not evidenced, so not level 4.",
                     [E("Initial use cases were focused on the back office or had a human in the loop.", ["S21"])]),
            "talent": A(4, "More than 300 data scientists and AI developers on a shared platform.",
                        "Vendor-announced figure; career paths and reskilling not evidenced.",
                        [E("300+ data scientists and AI developers use the platform.", ["S20"])]),
            "opmodel": A(4, "A shared platform with a multi-model approach used across the group.",
                         "Evidence is vendor-authored; funding model and business ownership are not evidenced.",
                         [E("Multiple models via Model Garden chosen by task ('right LLM for the right task').", ["S20", "S25"])]),
            "adoption": A(3, "A frontline knowledge tool was rolled out to 10,000+ colleagues.",
                          "Rollout to a subset of staff; usage and value tracking not evidenced, so not level 4.",
                          [E("Frontline knowledge tool rolled out to 10,000+ colleagues (CEO remarks).", ["S23"])]),
        },
        "signals": {
            "uc1": ("live", "Frontline knowledge tool rolled out to 10,000+ colleagues.", ["S23"]),
            "uc2": ("adjacent", "Agentic AI for customer interactions in prototype (customer-facing).", ["S20"]),
            "uc3": ("adjacent", "Reported use cases include claims and underwriting.", ["S20"]),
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
