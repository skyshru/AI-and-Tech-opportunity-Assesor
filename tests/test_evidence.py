"""Evidence confidence: credibility, recency, relevance and independent corroboration."""
from datetime import date

import pytest

from core.evidence import HIGH, LOW, MEDIUM, NOT_ASSESSED, assess_confidence, parse_pub, recency_factor

REF = date(2026, 12, 6)


def src(kind, origin, published="2025-06"):
    return {"kind": kind, "origin": origin, "published": published}


SOURCES = {
    "press_a": src("press", "story-a"),
    "press_b": src("press", "story-b"),
    "press_a2": src("press", "story-a"),            # repeats story-a
    "vendor_a": src("vendor", "vendor-a"),
    "company_a": src("company", "co-a"),
    "old_press": src("press", "story-old", "2016-01"),
    "undated": src("press", "story-undated", None),
}


def item(sids, relevance="direct", **kw):
    return {"text": "x", "sources": sids, "relevance": relevance, **kw}


def test_no_evidence_is_not_assessed():
    r = assess_confidence([], REF, SOURCES)
    assert r["label"] == NOT_ASSESSED and r["strength"] == 0 and r["n_origins"] == 0


def test_indirect_only_is_not_assessed():
    r = assess_confidence([item(["press_a"], "indirect")], REF, SOURCES)
    assert r["label"] == NOT_ASSESSED and r["n_indirect"] == 1


def test_two_articles_repeating_one_story_count_once():
    one = assess_confidence([item(["press_a"])], REF, SOURCES)
    two = assess_confidence([item(["press_a"]), item(["press_a2"])], REF, SOURCES)
    assert two["n_origins"] == 1
    assert two["strength"] == one["strength"]
    assert two["label"] != HIGH, "a single origin cannot reach High confidence"
    assert any("Single origin" in n for n in two["notes"])


def test_citing_two_sources_in_one_item_is_one_claim():
    r = assess_confidence([item(["press_a", "press_b"])], REF, SOURCES)
    assert r["n_origins"] == 1


def test_two_independent_origins_can_reach_high():
    r = assess_confidence([item(["press_a"]), item(["press_b"])], REF, SOURCES)
    assert r["n_origins"] == 2 and r["strength"] > 0.8 and r["label"] == HIGH


def test_single_vendor_item_is_low():
    r = assess_confidence([item(["vendor_a"])], REF, SOURCES)
    assert r["label"] == LOW
    assert any("No independent source" in n for n in r["notes"])


def test_single_press_item_is_medium():
    assert assess_confidence([item(["press_a"])], REF, SOURCES)["label"] == MEDIUM


def test_old_source_scores_lower_than_recent_one():
    old = assess_confidence([item(["old_press"])], REF, SOURCES)
    new = assess_confidence([item(["press_a"])], REF, SOURCES)
    assert old["strength"] < new["strength"]
    assert any("Oldest source" in n for n in old["notes"])


def test_undated_source_is_flagged_not_dated():
    r = assess_confidence([item(["undated"])], REF, SOURCES)
    assert any("no verifiable publication date" in n for n in r["notes"])


def test_confidence_is_not_a_count_of_items():
    many_vendor = assess_confidence([item(["vendor_a"])] * 5, REF, SOURCES)
    assert many_vendor["label"] == LOW and many_vendor["n_origins"] == 1


def test_verify_flag_is_reported():
    r = assess_confidence([item(["press_a"], verify=True)], REF, SOURCES)
    assert any("originating source" in n for n in r["notes"])


@pytest.mark.parametrize("s,expected", [("2025-04-07", date(2025, 4, 7)), ("2021-01", date(2021, 1, 15)), ("2024", date(2024, 6, 15)),
                                        (None, None), ("", None)])
def test_parse_pub(s, expected):
    assert parse_pub(s) == expected


def test_recency_factor_bands():
    assert recency_factor(date(2025, 1, 1), REF) == 1.0
    assert recency_factor(date(2021, 1, 1), REF) == 0.85
    assert recency_factor(date(2015, 1, 1), REF) == 0.6
    assert recency_factor(None, REF) == 0.85
