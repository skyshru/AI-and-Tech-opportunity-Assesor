"""Evidence quality scoring.

Confidence is not a count of evidence entries. It combines, for each DIRECT evidence item:
  source credibility (kind) x recency x relevance
and then counts INDEPENDENT origins only: sources that report the same announcement or story
share an origin and are merged, so two articles repeating one press release count once.
"""
from __future__ import annotations

from datetime import date

from .data import ASSESSMENT_DATE, SOURCES

KIND_WEIGHT = {"filing": 1.0, "company": 0.8, "press": 0.7, "analyst": 0.7, "vendor": 0.5, "tertiary": 0.4}
INDEPENDENT_KINDS = {"filing", "press", "analyst"}   # authored by someone other than the company or a vendor selling to it
UNKNOWN_DATE_FACTOR = 0.85

NOT_ASSESSED = "Not assessed"
HIGH, MEDIUM, LOW = "High", "Medium", "Low"


def parse_pub(s: str | None) -> date | None:
    """Parse 'YYYY-MM-DD', 'YYYY-MM' or 'YYYY'. Returns None when unknown."""
    if not s:
        return None
    parts = [int(p) for p in s.split("-")]
    y = parts[0]
    m = parts[1] if len(parts) > 1 else 6
    d = parts[2] if len(parts) > 2 else 15
    return date(y, m, d)


def recency_factor(pub: date | None, ref: date) -> float:
    if pub is None:
        return UNKNOWN_DATE_FACTOR
    age_years = (ref - pub).days / 365.25
    if age_years <= 3:
        return 1.0
    if age_years <= 6:
        return 0.85
    return 0.6


def source_score(sid: str, ref: date, sources: dict = SOURCES) -> float:
    s = sources[sid]
    return KIND_WEIGHT[s["kind"]] * recency_factor(parse_pub(s["published"]), ref)


def item_score(item: dict, ref: date, sources: dict = SOURCES) -> float:
    """Best-scoring cited source for the item (cited sources describe one claim)."""
    return max(source_score(sid, ref, sources) for sid in item["sources"])


def assess_confidence(evidence: list[dict], ref: date | None = None, sources: dict = SOURCES) -> dict:
    ref = ref or parse_pub(ASSESSMENT_DATE)
    direct = [e for e in evidence if e["relevance"] == "direct"]
    indirect = [e for e in evidence if e["relevance"] != "direct"]
    if not direct:
        return {"label": NOT_ASSESSED, "strength": 0.0, "n_direct": 0, "n_indirect": len(indirect),
                "n_origins": 0, "notes": ["No direct evidence. Indirect items are context only."] if indirect else []}

    # union-find over origins: all origins cited by one item are one claim
    parent: dict[str, str] = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    for e in direct:
        origins = [sources[sid]["origin"] for sid in e["sources"]]
        for o in origins[1:]:
            union(origins[0], o)
        find(origins[0])

    clusters: dict[str, dict] = {}
    for e in direct:
        root = find(sources[e["sources"][0]]["origin"])
        c = clusters.setdefault(root, {"score": 0.0, "kinds": set(), "dates": []})
        c["score"] = max(c["score"], item_score(e, ref, sources))
        for sid in e["sources"]:
            c["kinds"].add(sources[sid]["kind"])
            c["dates"].append(parse_pub(sources[sid]["published"]))

    strength = 1.0
    for c in clusters.values():
        strength *= (1 - c["score"])
    strength = 1 - strength
    n = len(clusters)

    if strength >= 0.80 and n >= 2:
        label = HIGH
    elif strength >= 0.55:
        label = MEDIUM
    else:
        label = LOW

    notes = []
    if n == 1:
        notes.append("Single origin: sources reporting the same announcement count once.")
    if not any(c["kinds"] & INDEPENDENT_KINDS for c in clusters.values()):
        notes.append("No independent source: evidence is company- or vendor-authored.")
    elif all(c["kinds"] <= {"vendor", "company", "tertiary"} for c in clusters.values()):
        notes.append("All evidence is company- or vendor-authored.")
    known = [d for c in clusters.values() for d in c["dates"] if d]
    if known and (ref - min(known)).days / 365.25 > 3:
        notes.append(f"Oldest source is from {min(known).year}.")
    if any(d is None for c in clusters.values() for d in c["dates"]):
        notes.append("At least one source has no verifiable publication date.")
    if any(e.get("verify") for e in direct):
        notes.append("An originating source still needs to be confirmed.")
    return {"label": label, "strength": round(strength, 3), "n_direct": len(direct), "n_indirect": len(indirect),
            "n_origins": n, "notes": notes}
