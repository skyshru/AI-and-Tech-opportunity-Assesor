"""Static reference data: sources, companies, maturity rubric, use cases.

Everything factual here traces to a public source listed in SOURCES.
Scores are analyst judgements (outside-in) and are labelled as such in the UI.
"""

DIMENSIONS = [
    ("tech", "Technology & Cloud"),
    ("data", "Data Foundations"),
    ("ai", "AI Capability"),
    ("gov", "Governance & Risk"),
    ("talent", "Talent & Skills"),
    ("opmodel", "Operating Model"),
    ("adoption", "Adoption & Change"),
]
DIM_LABEL = dict(DIMENSIONS)

LEVELS = {
    1: "Ad hoc",
    2: "Developing",
    3: "Defined",
    4: "Managed",
    5: "Leading",
}

RUBRIC = {
    "tech": [
        "Mostly legacy on-premises systems; cloud use is isolated.",
        "Cloud pilots exist; integration between legacy and cloud is manual.",
        "Cloud strategy defined; a meaningful share of workloads migrated.",
        "Most workloads cloud-enabled; APIs and platforms reused across teams.",
        "Cloud-native estate; data centres exited; platform engineering at scale.",
    ],
    "data": [
        "Data siloed; no ownership or quality measures.",
        "Some data catalogues; quality handled project by project.",
        "Enterprise data standards and owners defined for key domains.",
        "Governed data products; quality monitored; access controlled.",
        "Real-time, governed data products widely reused for AI.",
    ],
    "ai": [
        "No production AI; experiments only.",
        "A few isolated models or pilots.",
        "Several production use cases with a repeatable build process.",
        "Shared AI platform; many use cases in production, measured.",
        "AI embedded in core products and operations; multi-model, agentic.",
    ],
    "gov": [
        "No AI-specific policy; usage unmanaged or banned.",
        "Basic policy; reviews are ad hoc.",
        "Defined AI/model-risk framework with named owners.",
        "Controls built into delivery (design-time and runtime); human oversight.",
        "Continuous monitoring, auditability and regulator-ready evidence.",
    ],
    "talent": [
        "Few data/AI specialists; heavy vendor reliance.",
        "Small central team; skills uneven.",
        "Dedicated data/AI teams in key units.",
        "Large AI/data community with career paths and reskilling.",
        "Deep AI bench; attracts top talent; broad AI literacy.",
    ],
    "opmodel": [
        "Initiatives run by individual teams with no coordination.",
        "Informal centre of excellence.",
        "Central AI/data team plus business sponsors.",
        "Shared platform; business units build on common services.",
        "Product-led model; federated delivery with clear funding and KPIs.",
    ],
    "adoption": [
        "Little user uptake; tools unused or blocked.",
        "Pilot users only; low awareness.",
        "Tools rolled out to selected groups with training.",
        "Broad access; usage and value tracked.",
        "Daily use at scale; adoption drives redesigned processes.",
    ],
}

# ---------------------------------------------------------------- sources
SOURCES = {
    "S1": ("AWS case study: Capital One all in on AWS", "https://aws.amazon.com/de/solutions/case-studies/capital-one-all-in-on-aws/", "Vendor case study"),
    "S2": ("Diginomica: Capital One closes its data centres and goes all-in on AWS (Jan 2021)", "https://diginomica.com/capital-one-closes-its-data-centres-and-goes-all-aws", "Trade press"),
    "S3": ("AWS Industries blog: Capital One using AWS machine learning at scale", "https://aws.amazon.com/blogs/industries/see-how-capital-one-is-using-aws-machine-learning-at-scale-to-transform-banking-and-payments", "Vendor blog"),
    "S4": ("Euromoney: Prem Natarajan on Capital One's AI stairway to heaven", "https://www.euromoney.com/article/2eh2s01l11023kmxtleyo/fintech/prem-natarajan-on-capital-ones-ai-stairway-to-heaven/", "Trade press"),
    "S5": ("TWIML AI Podcast: How Capital One delivers multi-agent systems (R. Shetty)", "https://twimlai.com/go/765", "Interview"),
    "S6": ("VentureBeat: Why Capital One built its multi-agent AI platform around open-weight models", "https://venturebeat.com/ai/why-capital-one-built-its-multi-agent-ai-platform-around-open-weight-models/", "Trade press"),
    "S7": ("Capital One: Eno intelligent assistant", "https://www.capitalone.com/learn-grow/tech-innovation/eno-chatbot-banking-conversations-next-level/", "Company website"),
    "S8": ("Capital One Tech: agentic AI for car buying", "https://www.capitalone.com/tech/ai/future-of-ai-car-dealerships-shopping/", "Company website"),
    "S9": ("JPMorgan Chase 2024 Annual Report: COO letter (J. Piepszak)", "https://www.jpmorganchase.com/ir/annual-report/2024/ar-ceo-letter-jennifer-piepszak", "Company annual report"),
    "S10": ("NBC News: JPMorgan gives employees an AI assistant", "https://www.nbcnews.com/business/business-news/jpmorgan-chase-giving-employees-an-ai-assistant-powered-chatgpt-maker-ope-rcna166045", "News"),
    "S11": ("Constellation Research: JPMorgan Chase's IT and AI bets", "https://www.constellationr.com/insights/news/jpmorgan-chases-it-ai-bets-where-returns-are", "Analyst coverage"),
    "S12": ("GuruFocus: JPMorgan $18B tech spend for 2025", "https://www.gurufocus.com/news/2875894/jpmorgan-big-move-18-billion-tech-spend-signals-ai-push-for-2025", "Financial news"),
    "S13": ("Fortune: JPMorgan chatbot 'research analyst' on LLM Suite", "https://fortune.com/2024/07/26/jpmorgan-chatbot-research-analyst-llm-suite-openai-chatgpt-asset-wealth-managemnet-jamie-dimon/", "News"),
    "S14": ("Ally Financial Form 10-K FY2024 (SEC EDGAR)", "https://www.sec.gov/Archives/edgar/data/40729/000004072925000006/ally-20241231.htm", "SEC filing"),
    "S15": ("Ally press release: launches proprietary enterprise AI platform (Sep 2023)", "https://media.ally.com/2023-09-19-Ally-launches-proprietary,-enterprise-AI-platform", "Company press release"),
    "S16": ("Microsoft customer story: Ally on Azure", "https://www.microsoft.com/en/customers/story/1715820133841482699-ally-azure-banking-en-united-states", "Vendor case study"),
    "S17": ("Ally press release: rolls out proprietary AI platform enterprise-wide (Jul 2025)", "https://media.ally.com/2025-07-23-Ally-Financial-rolls-out-proprietary-AI-platform-enterprise-wide", "Company press release"),
    "S18": ("TechTarget: Ally's generative AI strategy eyes multiple LLMs, AI agents", "https://www.techtarget.com/it-strategy/feature/Allys-generative-AI-strategy-eyes-multiple-LLMs-AI-agents", "Trade press"),
    "S19": ("American Banker: Ally's foray into generative AI", "https://www.americanbanker.com/news/ally-banks-foray-into-generative-ai-we-dont-want-to-stand-still", "Trade press"),
    "S20": ("Google Cloud press: Lloyds Banking Group accelerates AI innovation (Apr 2025)", "https://www.googlecloudpresscorner.com/2025-04-09-Lloyds-Banking-Group-Accelerates-AI-Innovation-with-Google-Cloud", "Vendor press release"),
    "S21": ("American Banker: 'We want to enable the whole bank with AI' - Lloyds", "https://www.americanbanker.com/news/lloyds-bank-moves-forward-with-ai-using-google-technology", "Trade press"),
    "S22": ("Bloomberg: Lloyds expects GBP 100M boost from AI spend in 2026 (Jan 2026)", "https://www.bloomberg.com/news/articles/2026-01-29/lloyds-expects-100-million-boost-from-ai-spend-in-2026", "News"),
    "S23": ("Diginomica: Lloyds CEO on digital transformation", "https://diginomica.com/lloyds-banking-group-ceo-charlie-nunn-digital-transformation-lots-tech-successes-were-just", "Trade press"),
    "S24": ("Diginomica: Lloyds employee experience with ServiceNow generative AI", "https://diginomica.com/lloyds-banking-group-aims-transformed-employee-experience-using-servicenows-generative-ai-tools", "Trade press"),
    "S25": ("Google Cloud customer page: Lloyds Banking Group", "https://cloud.google.com/customers/lloydsbankinggroup", "Vendor case study"),
}

# ---------------------------------------------------------------- companies
# score = analyst judgement on the 1-5 rubric. evidence = public datapoints.
COMPANIES = {
    "Capital One": {
        "ticker": "COF (NYSE)",
        "hq": "McLean, Virginia, USA",
        "segment": "US consumer bank & card issuer",
        "employees": 76000,
        "profile": "Technology-led US bank that exited its data centres and runs on AWS. Public signals are strong on cloud and customer-facing AI; employee-side AI is less visible.",
        "scores": {"tech": 4.6, "data": 4.2, "ai": 4.5, "gov": 4.0, "talent": 4.0, "opmodel": 4.0, "adoption": 3.8},
        "rationale": {
            "tech": "Reported full exit from on-premises data centres; applications largely rebuilt cloud-native.",
            "data": "Cloud-scale data and ML in production; limited first-party detail on data governance.",
            "ai": "Customer assistant (Eno) plus multi-agent systems on customised open-weight models.",
            "gov": "Executives describe governance built into design and runtime for agentic systems.",
            "talent": "No direct public datapoint reviewed; inferred from the scale of its AI platform work.",
            "opmodel": "Describes a shared enterprise generative-AI platform.",
            "adoption": "Customer reach is visible; internal employee usage is not publicly quantified.",
        },
        "evidence": {
            "tech": [
                ("Reported as having closed all data centres and operating fully on AWS public cloud (Jan 2021).", ["S2"]),
                ("AWS case study states Capital One exited eight on-premises data centres by migrating to AWS.", ["S1"]),
                ("About 80% of applications reported rebuilt as cloud-native.", ["S2"]),
            ],
            "data": [("AWS-authored blog: cloud lets the company manage data at far larger scale and apply machine learning (vendor source).", ["S3"])],
            "ai": [
                ("Eno is a text-based banking assistant available to customers.", ["S7"]),
                ("Multi-agent platform built on open-weight (Llama) models customised with proprietary data.", ["S6"]),
                ("Chat Concierge: multi-agent assistant for auto-dealer websites that can take actions such as scheduling appointments.", ["S8", "S4"]),
            ],
            "gov": [
                ("Platform lead describes design-time and runtime governance, with guardrails across agent boundaries.", ["S5"]),
                ("Executive says governance is built in during development; early agent actions deliberately low-consequence.", ["S4"]),
            ],
            "talent": [],
            "opmodel": [("Described as running an enterprise generative-AI platform shared across use cases.", ["S5"])],
            "adoption": [("Eno available to customers at scale (customer adoption; employee usage not disclosed).", ["S7"])],
        },
        "signals": {
            "uc1": ("No public signal", "No internal knowledge-assistant rollout found in sources reviewed.", []),
            "uc2": ("Adjacent signal", "Customer-facing assistant (Eno) exists; no agent-assist tool found.", ["S7"]),
            "uc3": ("No public signal", "No document-extraction programme found in sources reviewed.", []),
            "uc4": ("No public signal", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("No public signal", "Cloud-native estate implies large cloud spend; FinOps automation not evidenced.", ["S2"]),
        },
    },
    "JPMorgan Chase": {
        "ticker": "JPM (NYSE)",
        "hq": "New York, USA",
        "segment": "Global universal bank",
        "employees": 315000,
        "profile": "Largest US bank by assets with a very large technology budget. Public signals centre on an enterprise-wide employee AI assistant (LLM Suite).",
        "scores": {"tech": 4.2, "data": 4.0, "ai": 4.7, "gov": 4.0, "talent": 4.6, "opmodel": 4.4, "adoption": 4.3},
        "rationale": {
            "tech": "Very large technology budget; CFO says modernisation spend is past its peak.",
            "data": "No direct public datapoint reviewed; inferred from AI scale.",
            "ai": "Enterprise-wide generative-AI platform in production.",
            "gov": "Platform framed as a controlled environment protecting customer and company data.",
            "talent": "Reported around 2,000 people working on AI.",
            "opmodel": "Shared platform on which business units build their own use cases.",
            "adoption": "Access given to 200,000+ colleagues; actual active usage not disclosed in sources reviewed.",
        },
        "evidence": {
            "tech": [
                ("About $18B technology spend planned for 2025, up $1B vs 2024 (CFO, investor day).", ["S12", "S11"]),
                ("CFO: 'probably past the point of peak modernization spend'.", ["S11"]),
            ],
            "data": [],
            "ai": [
                ("LLM Suite launched to 200,000+ colleagues in 2024 (annual report letter).", ["S9"]),
                ("LLM Suite is a portal to external LLMs, launched with an OpenAI model.", ["S10", "S13"]),
            ],
            "gov": [("LLM Suite described as a controlled environment that protects customer and company data.", ["S9"])],
            "talent": [("Reporting from investor day counts about 2,000 people working on AI.", ["S11"])],
            "opmodel": [("LLM Suite lets businesses across the enterprise develop their own use cases on a shared platform.", ["S9"])],
            "adoption": [("200,000+ colleagues have access (access is not the same as active usage).", ["S9"])],
        },
        "signals": {
            "uc1": ("Live at scale", "LLM Suite employee assistant available to 200,000+ colleagues.", ["S9"]),
            "uc2": ("No public signal", "No agent-assist programme found in sources reviewed.", []),
            "uc3": ("Adjacent signal", "Reported everyday uses include summarising lengthy documents.", ["S10"]),
            "uc4": ("No public signal", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("No public signal", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
    "Ally Financial": {
        "ticker": "ALLY (NYSE)",
        "hq": "Detroit, Michigan, USA",
        "segment": "US digital direct bank (mid-sized)",
        "employees": 10700,
        "profile": "Mid-sized digital bank with a proprietary AI platform (Ally.ai). Its public story is the clearest example of a staged, governance-first rollout.",
        "scores": {"tech": 3.4, "data": 3.2, "ai": 3.7, "gov": 3.6, "talent": 3.2, "opmodel": 3.5, "adoption": 3.5},
        "rationale": {
            "tech": "Cloud-enabled majority of applications, but not fully cloud-native.",
            "data": "No direct public datapoint reviewed; inferred.",
            "ai": "Proprietary platform live; multi-LLM approach; enterprise-wide rollout in 2025.",
            "gov": "Initially restricted employee use until governance controls existed; formal model-risk framework.",
            "talent": "No direct public datapoint reviewed; inferred.",
            "opmodel": "Central platform with employee-generated use cases encouraged.",
            "adoption": "Contact-centre use case moved from pilot to production quickly; enterprise-wide rollout followed.",
        },
        "evidence": {
            "tech": [
                ("Reported that more than two-thirds of applications are cloud-enabled.", ["S16", "S18"]),
                ("10-K: digital direct bank dependent on technology; invests in cloud-based services and AI.", ["S14"]),
            ],
            "data": [],
            "ai": [
                ("Ally.ai proprietary enterprise AI platform launched Sep 2023 on Azure OpenAI Service.", ["S15"]),
                ("Multi-LLM strategy; preparing Amazon Bedrock and exploring agents.", ["S18"]),
                ("Jul 2025: rolled out enterprise-wide and moved use cases into production.", ["S17"]),
            ],
            "gov": [
                ("Initially banned employee use of GenAI until governance controls were set up.", ["S19", "S18"]),
                ("10-K: risk framework includes model risk and IT/cyber/data risk, led by CRO, CCO and independent risk function.", ["S14"]),
            ],
            "talent": [],
            "opmodel": [
                ("Proprietary platform rolled out enterprise-wide.", ["S17"]),
                ("Encourages employee-generated use cases.", ["S18"]),
            ],
            "adoption": [("First contact-centre use case: pilot at end of June 2023, production on 31 July; accuracy reported above 85%.", ["S16"])],
        },
        "signals": {
            "uc1": ("Adjacent signal", "Ally.ai rolled out enterprise-wide to streamline everyday tasks.", ["S17"]),
            "uc2": ("Live / pilot", "Contact-centre call transcription and summarisation moved from pilot to production.", ["S16"]),
            "uc3": ("No public signal", "No document-extraction programme found in sources reviewed.", []),
            "uc4": ("No public signal", "No IT service-desk AI found in sources reviewed.", []),
            "uc5": ("No public signal", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
    "Lloyds Banking Group": {
        "ticker": "LLOY (LSE)",
        "hq": "London, UK",
        "segment": "UK retail & commercial bank",
        "employees": 60000,
        "profile": "Large UK bank scaling generative AI on Google Cloud, starting with back-office and human-in-the-loop use cases and reporting value publicly.",
        "scores": {"tech": 3.6, "data": 3.5, "ai": 4.0, "gov": 3.8, "talent": 3.9, "opmodel": 3.8, "adoption": 3.7},
        "rationale": {
            "tech": "AI workloads moved to Vertex AI; wider estate modernisation not evidenced in sources reviewed.",
            "data": "No direct public datapoint reviewed; inferred.",
            "ai": "Dozens of ML and GenAI systems in production with reported financial value.",
            "gov": "Deliberately started with back-office or human-in-the-loop use cases.",
            "talent": "300+ data scientists and AI developers on the shared platform.",
            "opmodel": "Shared platform with a multi-model approach chosen by task.",
            "adoption": "Frontline knowledge tool rolled out to 10,000+ colleagues.",
        },
        "evidence": {
            "tech": [("ML and GenAI platform migrated to Google Cloud Vertex AI in 2024.", ["S20", "S25"])],
            "data": [],
            "ai": [
                ("More than 80 new ML use cases and 18+ GenAI systems in production (Apr 2025).", ["S20", "S21"]),
                ("Reported 50 GenAI use cases scaled to production; GBP 50M value in 2025 and GBP 100M expected in 2026 (Jan 2026).", ["S22"]),
            ],
            "gov": [("Initial use cases focused on the back office or had a human in the loop.", ["S21"])],
            "talent": [("300+ data scientists and AI developers use the platform.", ["S20"])],
            "opmodel": [("Multiple models via Model Garden chosen by task ('right LLM for the right task').", ["S20", "S25"])],
            "adoption": [("Frontline knowledge tool rolled out to 10,000+ colleagues (CEO remarks).", ["S23"])],
        },
        "signals": {
            "uc1": ("Live at scale", "Frontline knowledge tool rolled out to 10,000+ colleagues.", ["S23"]),
            "uc2": ("Adjacent signal", "Agentic AI for customer interactions in prototype (customer-facing).", ["S20"]),
            "uc3": ("Adjacent signal", "Reported use cases include claims and underwriting.", ["S20"]),
            "uc4": ("Adjacent signal", "ServiceNow Now Assist virtual agent piloted for employee (HR) requests.", ["S24"]),
            "uc5": ("No public signal", "No cloud-cost automation found in sources reviewed.", []),
        },
    },
}

HEADROOM = {"Live at scale": 0.5, "Live / pilot": 0.7, "Adjacent signal": 0.9, "No public signal": 1.0}

# ---------------------------------------------------------------- use cases
USE_CASES = {
    "uc1": {
        "name": "Internal knowledge assistant",
        "lever": "Reduce time spent searching policies, procedures and internal documents.",
        "risks": "Document quality, access controls, privacy, hallucination risk, adoption.",
        "owner": "COO / Head of Operations (business); CIO (platform)",
        "kpis": "Hours saved per user per week; answer accuracy; weekly active users",
        "inherent_risk": 3.0,
        "months_to_value": 6,
        "base_build": 3_000_000,
        "fit": {"data": .25, "gov": .20, "ai": .15, "tech": .10, "adoption": .20, "talent": .05, "opmodel": .05},
        "depends": "Document clean-up and permissions; approved AI usage policy",
    },
    "uc2": {
        "name": "Customer-support agent assist",
        "lever": "Reduce after-call work and improve response consistency.",
        "risks": "Human review, integration, quality, escalation and customer-data handling.",
        "owner": "Head of Customer Operations",
        "kpis": "After-call work minutes; first-contact resolution; QA score",
        "inherent_risk": 3.5,
        "months_to_value": 9,
        "base_build": 2_500_000,
        "fit": {"tech": .20, "ai": .15, "adoption": .25, "gov": .15, "data": .10, "opmodel": .10, "talent": .05},
        "depends": "Telephony/CRM integration; human-review process",
    },
    "uc3": {
        "name": "Document intake and extraction",
        "lever": "Reduce manual classification and data-entry work.",
        "risks": "Accuracy by document type, exception rates, auditability, PII exposure.",
        "owner": "Head of Operations; Chief Data Officer",
        "kpis": "Straight-through rate; extraction accuracy by document type; cost per document",
        "inherent_risk": 4.0,
        "months_to_value": 12,
        "base_build": 3_500_000,
        "fit": {"data": .30, "ai": .20, "tech": .15, "gov": .20, "opmodel": .05, "talent": .05, "adoption": .05},
        "depends": "Document taxonomy; PII controls; exception-handling workflow",
    },
    "uc4": {
        "name": "IT service-desk triage",
        "lever": "Improve routing and shorten resolution time.",
        "risks": "Ticket taxonomy, system integration, security and change adoption.",
        "owner": "CIO / Head of IT Service Management",
        "kpis": "Mean time to resolve; first-touch routing accuracy; tickets auto-resolved",
        "inherent_risk": 2.0,
        "months_to_value": 4,
        "base_build": 1_500_000,
        "fit": {"tech": .25, "data": .20, "adoption": .20, "opmodel": .15, "ai": .10, "gov": .05, "talent": .05},
        "depends": "Clean ticket taxonomy; ITSM tool integration",
    },
    "uc5": {
        "name": "Cloud cost anomaly & rightsizing",
        "lever": "Reduce waste and improve infrastructure cost visibility.",
        "risks": "Workload criticality, performance/SLA constraints, approval gates, false positives.",
        "owner": "CIO / Head of Cloud Engineering (FinOps)",
        "kpis": "Cloud spend avoided; anomalies resolved; % spend tagged to owners",
        "inherent_risk": 2.5,
        "months_to_value": 5,
        "base_build": 1_200_000,
        "fit": {"tech": .35, "data": .20, "opmodel": .20, "gov": .10, "talent": .10, "ai": .025, "adoption": .025},
        "depends": "Resource tagging; SLA-aware approval gates",
    },
}
