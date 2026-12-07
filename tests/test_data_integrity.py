"""Validate source references, company data structures and the assumption registry."""
import re

import pytest

from core.assumptions import (ALL_ASSUMPTIONS, COST_PER_HOUR_SPEC, GLOBAL_ASSUMPTIONS, HEADROOM_PRIORS, USE_CASE_ASSUMPTIONS)
from core.data import (ASSESSMENT_DATE, COMPANIES, DIM_KEYS, KIND_LABEL, NOT_ASSESSED, REVIEW_LABEL, SEARCH_DATE, SIGNAL_STATUS, SOURCES, USE_CASES)
from core.evidence import KIND_WEIGHT, parse_pub

COMPANY_NAMES = list(COMPANIES)


def test_four_organisations_and_five_use_cases():
    assert len(COMPANIES) == 4
    assert set(USE_CASES) == {"uc1", "uc2", "uc3", "uc4", "uc5"}


@pytest.mark.parametrize("sid", list(SOURCES))
def test_source_records_are_complete(sid):
    s = SOURCES[sid]
    assert s["title"] and s["origin"]
    assert s["url"].startswith("http")
    assert s["kind"] in KIND_WEIGHT and s["kind"] in KIND_LABEL
    assert re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", s["published"]) if s["published"] else True
    parse_pub(s["published"])  # must not raise
    assert s["review"] in REVIEW_LABEL
    assert s["accessed"] == (SEARCH_DATE if s["review"] == "summary" else ASSESSMENT_DATE)
    assert s["note"], "every source needs a note on what it was used for or why it was not"


@pytest.mark.parametrize("name", COMPANY_NAMES)
def test_all_references_resolve(name):
    c = COMPANIES[name]
    for sid in c["employees"]["sources"]:
        assert sid in SOURCES
    for d in DIM_KEYS:
        for e in c["assessments"][d]["evidence"]:
            assert e["sources"], f"{name}/{d}: evidence without sources"
            assert e["relevance"] in ("direct", "indirect")
            for sid in e["sources"]:
                assert sid in SOURCES, f"{name}/{d}: unknown source {sid}"
    for uc, (code, note, sids) in c["signals"].items():
        assert uc in USE_CASES and code in SIGNAL_STATUS and note
        assert all(s in SOURCES for s in sids)
        if code != "none":
            assert sids, f"{name}/{uc}: evidenced status needs a source"


@pytest.mark.parametrize("name", COMPANY_NAMES)
def test_scores_are_integers_or_not_assessed(name):
    for d in DIM_KEYS:
        a = COMPANIES[name]["assessments"][d]
        if a["score"] is None:
            assert a["rationale"].startswith(NOT_ASSESSED)
        else:
            assert isinstance(a["score"], int) and 1 <= a["score"] <= 5
            assert a["limits"], "every score needs its limits / why-not-higher"


@pytest.mark.parametrize("name", COMPANY_NAMES)
def test_no_score_without_direct_evidence(name):
    for d in DIM_KEYS:
        a = COMPANIES[name]["assessments"][d]
        direct = [e for e in a["evidence"] if e["relevance"] == "direct"]
        if a["score"] is not None:
            assert direct, f"{name}/{d} has a score but no direct evidence"
        else:
            assert not direct, f"{name}/{d} has direct evidence but is not scored"


@pytest.mark.parametrize("name,dim", [("Capital One", "talent"), ("JPMorgan Chase", "data"), ("Ally Financial", "data"),
                                      ("Lloyds Banking Group", "data")])
def test_previously_unsupported_scores_are_not_assessed(name, dim):
    assert COMPANIES[name]["assessments"][dim]["score"] is None


def test_use_case_definitions():
    for uc, u in USE_CASES.items():
        assert abs(sum(u["fit"].values()) - 1.0) < 1e-9, uc
        assert set(u["fit"]) <= set(DIM_KEYS) and set(u["requires"]) <= set(DIM_KEYS)
        assert all(1 <= lvl <= 5 for lvl in u["requires"].values())
        assert 1 <= u["inherent_risk"] <= 5 and u["months_to_value"] > 0


def test_assumption_registry_is_well_formed():
    seen = set()
    for a in ALL_ASSUMPTIONS:
        assert a.low <= a.default <= a.high, a.key
        assert a.step > 0 and a.definition and a.unit and a.basis
        assert (a.scope, a.key) not in seen
        seen.add((a.scope, a.key))
    for uc, lst in USE_CASE_ASSUMPTIONS.items():
        keys = {a.key for a in lst}
        assert "base_build" in keys
        if uc != "uc5":
            assert {"cash_share", "redeploy_share"} <= keys
        assert sum(a.default for a in lst if a.key in ("cash_share", "redeploy_share")) <= 1.0


def test_headroom_priors_are_ordered_and_not_100_for_no_evidence():
    for status, (lo, mid, hi) in HEADROOM_PRIORS.items():
        assert 0 <= lo <= mid <= hi <= 1
    assert HEADROOM_PRIORS[SIGNAL_STATUS["none"]][1] < 1.0, "absence of evidence must not imply 100% headroom"


def test_no_unverified_fx_assumption_remains():
    assert "fx_usd_per_gbp" not in {a.key for a in GLOBAL_ASSUMPTIONS}
    assert "GBP" not in "".join(a.basis for a in GLOBAL_ASSUMPTIONS if a.key != "cost_per_hour")


def test_labour_cost_basis_cites_both_public_figures_and_says_it_is_a_judgement():
    b = COST_PER_HOUR_SPEC.basis
    assert "46.89" in b and "73.92" in b and "S31" in b and "judgement" in b and "S32" in b
    assert "S31" in SOURCES and "73.92" in SOURCES["S31"]["note"]
    assert SOURCES["S32"]["published"] == "2020-12-15" and "NOT used" in SOURCES["S32"]["note"]


def test_headcounts_verified_against_primary_documents():
    assert COMPANIES["Capital One"]["employees"]["value"] == 52600 and "Verified" in COMPANIES["Capital One"]["employees"]["status"]
    assert COMPANIES["JPMorgan Chase"]["employees"]["value"] == 317233 and "Verified" in COMPANIES["JPMorgan Chase"]["employees"]["status"]
    for name in ("Ally Financial", "Lloyds Banking Group"):
        status = COMPANIES[name]["employees"]["status"]
        assert "Verified" not in status and ("Not confirmed" in status or "Unresolved" in status)
    for sid in ("S27", "S28"):
        assert SOURCES[sid]["review"] == "full"


def test_claims_that_could_not_be_traced_are_not_used_as_scored_evidence():
    ally_tech = COMPANIES["Ally Financial"]["assessments"]["tech"]
    assert ally_tech["score"] is None and "two-thirds" in ally_tech["rationale"]
    assert not any("two-thirds" in e["text"] for e in ally_tech["evidence"])
    # the 'banned GenAI' statement is attributed to the article that contains it, not to American Banker
    for e in COMPANIES["Ally Financial"]["assessments"]["gov"]["evidence"]:
        if "Banned employee use" in e["text"]:
            assert e["sources"] == ["S18"]
    # unverified secondary claims are context only
    for e in COMPANIES["Lloyds Banking Group"]["assessments"]["ai"]["evidence"]:
        if "S22" in e["sources"]:
            assert e["relevance"] == "indirect" and e["verify"]


def test_primary_source_findings_are_reflected_in_scores():
    assert COMPANIES["JPMorgan Chase"]["assessments"]["gov"]["score"] == 2
    assert COMPANIES["Ally Financial"]["assessments"]["adoption"]["score"] == 4
    assert COMPANIES["Lloyds Banking Group"]["signals"]["uc1"][0] == "pilot"
    assert COMPANIES["Ally Financial"]["signals"]["uc2"][0] == "live"
