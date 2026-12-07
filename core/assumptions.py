"""Assumption registry for TechValue Lens.

Every number that drives the economics lives here with a name, definition, unit, default,
editable range, kind and basis. Nothing in this file is a company-reported figure except where
kind == PUBLIC_FACT and the basis cites a source.
"""
from __future__ import annotations

from dataclasses import dataclass

PUBLIC_FACT = "Public fact"
ANALYST = "Analyst assumption"
HEURISTIC = "Modelling heuristic"

PLACEHOLDER = "Analyst placeholder; no public benchmark applied. Replace with internal data before relying on it."


@dataclass(frozen=True)
class Assumption:
    key: str
    name: str
    definition: str
    unit: str
    default: float
    low: float
    high: float
    step: float
    kind: str
    basis: str
    scope: str = "global"      # "global" or a use-case id

    def clamp(self, v: float) -> float:
        return min(self.high, max(self.low, v))


# ---------------------------------------------------------------- global assumptions
GLOBAL_ASSUMPTIONS: list[Assumption] = [
    Assumption("discount_rate", "Discount rate",
               "Rate used to convert future yearly cash flows into today's money (present value).",
               "% per year", 0.10, 0.05, 0.20, 0.01, ANALYST,
               "Illustrative corporate hurdle rate; not company-reported. Higher rates reduce NPV but do not change ROI."),
    Assumption("ramp_y1", "Benefit ramp, year 1",
               "Share of steady-state benefit realised in year 1 (rollout and adoption build-up).",
               "share of steady state", 0.40, 0.10, 1.0, 0.05, ANALYST, PLACEHOLDER),
    Assumption("ramp_y2", "Benefit ramp, year 2", "Share of steady-state benefit realised in year 2.",
               "share of steady state", 0.80, 0.10, 1.0, 0.05, ANALYST, PLACEHOLDER),
    Assumption("ramp_y3", "Benefit ramp, year 3", "Share of steady-state benefit realised in year 3.",
               "share of steady state", 1.00, 0.10, 1.0, 0.05, ANALYST, PLACEHOLDER),
    Assumption("weeks_per_year", "Productive weeks per year",
               "Working weeks per employee per year, used to convert weekly time savings to annual hours.",
               "weeks", 46, 40, 52, 1, ANALYST, "Typical allowance for leave and public holidays; not company-reported."),
    Assumption("integration_pct", "Integration and change cost",
               "One-off integration, change management and testing cost as a share of the build cost.",
               "share of build cost", 0.25, 0.0, 1.0, 0.05, ANALYST, PLACEHOLDER),
    Assumption("run_floor_pct", "Minimum annual run cost",
               "Lower bound on yearly running cost (support, monitoring, model upkeep) as a share of one-off cost.",
               "share of one-off cost", 0.15, 0.05, 0.50, 0.01, ANALYST, PLACEHOLDER),
    Assumption("build_exponent", "Build-cost scale exponent",
               "Build cost = base build cost x (employees / 50,000) ^ exponent. 0 means size does not matter; "
               "1 means cost grows in proportion to headcount.",
               "exponent", 0.5, 0.0, 1.0, 0.05, HEURISTIC,
               "A simple heuristic that larger organisations pay more but with economies of scale (0.5 = square root). "
               "It is NOT an established industry costing method. Real costs depend on integration complexity, "
               "not headcount; see the sensitivity table."),
    Assumption("readiness_floor", "Readiness floor",
               "Share of potential benefit captured even with the weakest foundations. Realisation = floor + (1 - floor) x feasibility.",
               "share", 0.50, 0.20, 1.0, 0.05, HEURISTIC,
               "Heuristic to reduce benefits where capability foundations are weaker. Not empirically calibrated."),
    Assumption("assumed_level", "Placeholder level for unassessed dimensions",
               "Capability level used in feasibility ONLY where a dimension could not be assessed from public evidence. "
               "Feasibility is also shown as a range using this level +/- 1.",
               "level (1-5)", 3, 1, 5, 1, HEURISTIC,
               "Neutral midpoint of the 1-5 rubric. It is not a finding about the organisation."),
    Assumption("fx_usd_per_gbp", "USD per GBP",
               "Exchange rate used to convert the GBP labour-cost anchor for Lloyds Banking Group into USD.",
               "USD per GBP", 1.2528, 1.0, 1.6, 0.01, PUBLIC_FACT,
               "Federal Reserve H.10 release dated 2024-12-30, rate for 2024-12-24 (source S30). A single-day rate, "
               "not an annual average; update for a different date."),
]

# ---------------------------------------------------------------- per-company labour cost
COST_PER_HOUR_DEFAULT_USD = 55.0
COST_PER_HOUR_SPEC = Assumption(
    "cost_per_hour", "Loaded cost per productive hour",
    "Salary, benefits and employer costs per hour actually worked. Used to value released staff time.",
    "USD per hour", COST_PER_HOUR_DEFAULT_USD, 25.0, 120.0, 1.0, ANALYST,
    "Analyst assumption. Context: BLS reports private-industry compensation of $44.67 per hour worked for all industries "
    "(Dec 2024, source S31); a finance-sector figure was not retrieved, so $55 is a judgement for a financial-services "
    "knowledge-worker mix. For Lloyds the default is the ONS financial-and-insurance labour cost of GBP 45.70 per hour "
    "(source S32; reference period not confirmed) converted at the USD per GBP rate.")

# ---------------------------------------------------------------- per use case
_P = PLACEHOLDER


def _a(uc, key, name, definition, unit, default, low, high, step, basis=_P, kind=ANALYST):
    return Assumption(key, name, definition, unit, default, low, high, step, kind, basis, uc)


USE_CASE_ASSUMPTIONS: dict[str, list[Assumption]] = {
    "uc1": [
        _a("uc1", "knowledge_share", "Knowledge workers", "Share of employees who regularly look up internal policies and documents.",
           "share of employees", 0.55, 0.10, 1.0, 0.05),
        _a("uc1", "adoption", "Active adoption", "Share of knowledge workers using the assistant regularly at steady state.",
           "share", 0.60, 0.10, 1.0, 0.05),
        _a("uc1", "hours_per_week", "Time saved per active user", "Hours of search and re-work avoided per active user per week.",
           "hours per week", 1.0, 0.1, 4.0, 0.1),
        _a("uc1", "cash_share", "Capacity converted to cash", "Share of released hours that becomes a cash saving (reduced hiring, attrition not backfilled, lower contractor spend).",
           "share of released hours", 0.10, 0.0, 1.0, 0.05),
        _a("uc1", "redeploy_share", "Capacity redeployed", "Share of released hours redeployed to other productive work (non-cash value). Cash + redeployed cannot exceed 100%.",
           "share of released hours", 0.40, 0.0, 1.0, 0.05),
        _a("uc1", "run_per_user", "Run cost per active user", "Licences, inference and support per active user per year.",
           "USD per user per year", 360.0, 50.0, 1500.0, 10.0),
        _a("uc1", "base_build", "Base build cost (50,000-employee reference)", "One-off build cost for an organisation of 50,000 employees, before scaling.",
           "USD", 3_000_000, 500_000, 10_000_000, 250_000),
    ],
    "uc2": [
        _a("uc2", "agent_share", "Contact-centre staff", "Contact-centre agents as a share of all employees.",
           "share of employees", 0.04, 0.005, 0.15, 0.005),
        _a("uc2", "calls_per_agent", "Contacts per agent", "Customer contacts handled per agent per year.",
           "contacts per year", 4000, 1000, 8000, 100),
        _a("uc2", "minutes_saved", "After-call work saved", "Minutes of after-call work avoided per contact.",
           "minutes per contact", 1.5, 0.2, 4.0, 0.1),
        _a("uc2", "adoption", "Agent adoption", "Share of agents using the tool at steady state.", "share", 0.70, 0.10, 1.0, 0.05),
        _a("uc2", "cash_share", "Capacity converted to cash", "Share of released hours that becomes a cash saving (lower staffing need, overtime or outsourcing).",
           "share of released hours", 0.35, 0.0, 1.0, 0.05),
        _a("uc2", "redeploy_share", "Capacity redeployed", "Share of released hours used for more or better customer handling (non-cash).",
           "share of released hours", 0.35, 0.0, 1.0, 0.05),
        _a("uc2", "run_per_user", "Run cost per agent", "Licences, inference and support per agent per year.",
           "USD per agent per year", 1200.0, 200.0, 4000.0, 50.0),
        _a("uc2", "base_build", "Base build cost (50,000-employee reference)", "One-off build cost before scaling.",
           "USD", 2_500_000, 500_000, 10_000_000, 250_000),
    ],
    "uc3": [
        _a("uc3", "docs_per_employee", "Documents per employee", "Documents (forms, statements, claims, correspondence) handled per employee per year.",
           "documents per employee per year", 100, 10, 500, 10),
        _a("uc3", "automatable", "Straight-through share", "Share of documents that can be processed without manual rework.",
           "share", 0.50, 0.10, 0.90, 0.05),
        _a("uc3", "minutes_saved", "Time saved per document", "Manual classification and data-entry minutes avoided per automated document.",
           "minutes per document", 6.0, 1.0, 20.0, 0.5),
        _a("uc3", "cash_share", "Capacity converted to cash", "Share of released hours that becomes a cash saving (reduced outsourcing, overtime or hiring).",
           "share of released hours", 0.40, 0.0, 1.0, 0.05),
        _a("uc3", "redeploy_share", "Capacity redeployed", "Share of released hours redeployed (non-cash).",
           "share of released hours", 0.30, 0.0, 1.0, 0.05),
        _a("uc3", "cost_per_doc", "Run cost per automated document", "Inference, human review and quality assurance per automated document.",
           "USD per document", 0.40, 0.05, 3.0, 0.05),
        _a("uc3", "base_build", "Base build cost (50,000-employee reference)", "One-off build cost before scaling.",
           "USD", 3_500_000, 500_000, 12_000_000, 250_000),
    ],
    "uc4": [
        _a("uc4", "tickets_per_employee", "IT tickets per employee", "IT service-desk tickets raised per employee per year.",
           "tickets per employee per year", 10.0, 1.0, 30.0, 0.5),
        _a("uc4", "share_triaged", "Tickets where triage helps", "Share of tickets that benefit from automated routing or triage.",
           "share", 0.50, 0.10, 0.90, 0.05),
        _a("uc4", "handler_minutes_saved", "Handler time saved", "Direct service-desk handling minutes saved per helped ticket. This is labour time.",
           "minutes per ticket", 6.0, 1.0, 20.0, 0.5),
        _a("uc4", "wait_minutes_saved", "User waiting time saved", "Minutes the requesting employee waits less per helped ticket. This is a service-level improvement, "
           "not handler labour, so it is NOT monetised unless the next assumption is raised above 0%.",
           "minutes per ticket", 14.0, 0.0, 60.0, 1.0),
        _a("uc4", "wait_value_pct", "Value of waiting time", "Value of one hour of waiting time as a share of the labour cost per hour. Default 0% (not monetised).",
           "share of labour cost", 0.0, 0.0, 0.5, 0.05),
        _a("uc4", "cash_share", "Handler capacity converted to cash", "Share of released handler hours that becomes a cash saving.",
           "share of released hours", 0.30, 0.0, 1.0, 0.05),
        _a("uc4", "redeploy_share", "Handler capacity redeployed", "Share of released handler hours redeployed (non-cash).",
           "share of released hours", 0.40, 0.0, 1.0, 0.05),
        _a("uc4", "cost_per_ticket", "Run cost per helped ticket", "Inference and maintenance cost per helped ticket.",
           "USD per ticket", 0.50, 0.05, 3.0, 0.05),
        _a("uc4", "base_build", "Base build cost (50,000-employee reference)", "One-off build cost before scaling.",
           "USD", 1_500_000, 250_000, 6_000_000, 250_000),
    ],
    "uc5": [
        _a("uc5", "spend_per_employee", "Cloud spend per employee", "Annual cloud infrastructure spend divided by employees. Cloud spend is not reported publicly "
           "for these organisations, so this is a placeholder.",
           "USD per employee per year", 5000, 500, 20000, 250,
           "Analyst placeholder. No company-reported cloud spend was found in the sources reviewed. This assumption strongly "
           "drives the use case, so validate it first."),
        _a("uc5", "savings_pct", "Addressable waste", "Share of cloud spend that is waste or over-provisioning identifiable by anomaly detection and rightsizing.",
           "share of cloud spend", 0.08, 0.01, 0.25, 0.01),
        _a("uc5", "capture", "Share actioned", "Share of identified savings actually implemented after approval gates and SLA checks.",
           "share", 0.60, 0.10, 1.0, 0.05),
        _a("uc5", "run_pct", "Run cost", "Tooling and FinOps effort as a share of cloud spend.",
           "share of cloud spend", 0.005, 0.001, 0.03, 0.001),
        _a("uc5", "base_build", "Base build cost (50,000-employee reference)", "One-off build cost before scaling.",
           "USD", 1_200_000, 250_000, 5_000_000, 100_000),
    ],
}

SCENARIOS = {
    "Conservative": {"benefit": 0.60, "cost": 1.25,
                     "why": "Benefits at 60% of base and costs 25% higher: slower adoption, weaker conversion of time saved, integration overruns."},
    "Base": {"benefit": 1.00, "cost": 1.00, "why": "Assumptions exactly as set in the register."},
    "Optimistic": {"benefit": 1.30, "cost": 0.90,
                   "why": "Benefits 30% above base and costs 10% lower: faster adoption, reuse of existing platform."},
}

# default headroom (low, central, high) by public-evidence status. These are priors, not findings.
STATUS_LIVE = "Live at scale (evidenced)"
STATUS_PILOT = "Live / pilot (evidenced)"
STATUS_ADJACENT = "Adjacent activity (evidenced)"
STATUS_NONE = "No evidence identified in sources reviewed"

HEADROOM_PRIORS = {
    STATUS_LIVE: (0.30, 0.50, 0.70),
    STATUS_PILOT: (0.50, 0.70, 0.90),
    STATUS_ADJACENT: (0.60, 0.80, 1.00),
    STATUS_NONE: (0.50, 0.75, 1.00),
}
HEADROOM_BASIS = (
    "Headroom is the share of the full opportunity assumed still to be captured. It is a prior set from the public-evidence "
    "status, NOT a finding. Not finding evidence of a capability does not show it is absent, so the default for "
    "'No evidence identified' is 75% (range 50-100%), not 100%. Review and adjust it per use case.")

ALL_ASSUMPTIONS: list[Assumption] = GLOBAL_ASSUMPTIONS + [a for lst in USE_CASE_ASSUMPTIONS.values() for a in lst]


def defaults_global() -> dict:
    return {a.key: a.default for a in GLOBAL_ASSUMPTIONS}


def defaults_uc() -> dict:
    return {uc: {a.key: a.default for a in lst} for uc, lst in USE_CASE_ASSUMPTIONS.items()}
