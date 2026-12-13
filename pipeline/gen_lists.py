#!/usr/bin/env python3
"""Build out/lists.html: the four annual lists, read from the map.

The lists never decide placement. Every name on them is one the map already
placed (out/map.json). data/lists.json holds the editorial copy, the calendar
and who pays for what; this script only selects and orders what the map says.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
sys.path.insert(0, str(ROOT / "pipeline"))

from htmlsafe import finish_page  # noqa: E402

TECH_LABEL = re.compile(r"\b(tech|technology|software|information technology|it services)\b", re.I)


def is_tech_label(label: str) -> bool:
    return bool(TECH_LABEL.search(label or ""))


def under_two(m: dict) -> list[dict]:
    """2025-26 firms, each with the incumbent line it shares the most with."""
    rows = []
    for n in m.get("newcos") or []:
        seeds = [x for x in n.get("neighbors") or [] if x.get("kind") == "seed"]
        top = (seeds or n.get("neighbors") or [None])[0]
        rows.append({
            "n": n["company"], "d": n.get("domain", ""),
            "yc": n.get("yc_label", ""), "yr": n.get("founded"),
            "cl": n.get("cluster_name", ""),
            "desk": top["name"] if top else "",
            "shared": (top or {}).get("shared", [])[:3],
            "br": n.get("bridge", ""), "u": n.get("source_url", ""),
        })
    rows.sort(key=lambda r: (r["cl"], r["n"].lower()))
    return rows


def first_sentence(text: str, cap: int = 260, floor: int = 90) -> str:
    """The gap, cut at sentence ends: keep adding sentences until it says something."""
    text = " ".join((text or "").split())
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z'\u2018\u201c])", text)
    out = ""
    for p in parts:
        out = (out + " " + p).strip()
        if len(out) >= floor:
            break
    if len(out) > cap:
        out = out[:cap].rsplit(" ", 1)[0].rstrip(",;:—- ") + "…"
    return out


def concedes_label(gap: str) -> bool:
    """The source sentence says the label is right and does not say what it hides."""
    lead = first_sentence(gap, floor=0).lower()
    return "accurate" in lead and " but " not in lead


def refiled(m: dict) -> list[dict]:
    """Index label contradicted by activity evidence, with a real gap sentence."""
    rows = []
    for s in m.get("sector_mismatches") or []:
        gap = (s.get("name_reality_gap") or "").strip()
        if s.get("sector_actual") in (None, "", "unclassified"):
            continue
        if not gap or gap.lower().startswith("none") or concedes_label(gap):
            continue
        rows.append({
            "n": s["company"], "lab": s.get("index_label", ""),
            "was": s.get("sector_claimed", ""), "is": s.get("sector_actual", ""),
            "gap": first_sentence(gap), "t": (s.get("evidence_tags") or [])[:4],
        })
    rows.sort(key=lambda r: r["n"].lower())
    return rows


def hidden_software(m: dict) -> list[dict]:
    """At least 20% software engineering staffed, under a label that is not tech."""
    rows = []
    for h in m.get("hidden_employers") or []:
        share = h.get("tech_staffing_share") or 0
        label = h.get("index_label", "")
        if share < 0.2 or h.get("label_is_tech") or is_tech_label(label):
            continue
        rows.append({"n": h["company"], "lab": label, "sh": share,
                     "t": (h.get("foreign_tags") or [])[:4]})
    rows.sort(key=lambda r: (-r["sh"], r["n"].lower()))
    return rows


def switch_list(m: dict) -> list[dict]:
    """Cross-industry pairs that run the same operations."""
    rows = []
    for t in m.get("op_twins") or []:
        if t.get("a_label") == t.get("b_label"):
            continue
        rows.append({
            "a": t["a_name"], "al": t.get("a_label", ""),
            "b": t["b_name"], "bl": t.get("b_label", ""),
            "v": t.get("op_similarity"),
            "cap": t.get("shared_portable_capabilities") or [],
            "fam": (t.get("shared_families") or [])[:3],
        })
    rows.sort(key=lambda r: -(r["v"] or 0))
    return rows


def fill(text: str, facts: dict) -> str:
    for k, v in facts.items():
        text = text.replace("{" + k + "}", str(v))
    if re.search(r"\{[a-z_]+\}", text):
        raise SystemExit(f"unfilled placeholder in lists copy: {text!r}")
    return text


def main() -> None:
    m = json.loads((OUT / "map.json").read_text(encoding="utf-8"))
    bridge_path = OUT / "poc_bridge.json"
    bridge = json.loads(bridge_path.read_text(encoding="utf-8")) if bridge_path.exists() else {}
    ed = json.loads((ROOT / "data" / "lists.json").read_text(encoding="utf-8"))
    st = m["stats"]
    bst = bridge.get("stats", {})

    rows = {
        "under-two": under_two(m),
        "refiled": refiled(m),
        "hidden-software": hidden_software(m),
        "switch": switch_list(m),
    }
    facts = {
        "n_newcos": len(rows["under-two"]),
        "drift": bst.get("n_yc_label_drift", st.get("n_yc_label_drift", "")),
        "mismatch_pct": f"{round((st.get('sector_mismatch_rate') or 0) * 100)}%",
    }
    ed["masthead"]["dek"] = fill(ed["masthead"]["dek"], facts)
    for li in ed["lists"]:
        li["explain"] = fill(li["explain"], facts)
        li["rows"] = rows[li["id"]]
        if not li["rows"]:
            raise SystemExit(f"list {li['id']} is empty; the map has not placed anyone on it")
        want = li.get("feature")
        hit = [i for i, r in enumerate(li["rows"]) if want in (r.get("n"), r.get("a"))]
        if want and not hit:
            print(f"lists: feature {want!r} is not on {li['id']}; the card shows row 1")
        li["feature_row"] = hit[0] if hit else 0

    payload = {
        "ed": ed,
        "stats": {
            "firms": st.get("n_total_firms"), "indexes": len(st.get("rows_per_index") or {}),
            "mismatch": facts["mismatch_pct"], "newcos": facts["n_newcos"],
            "generated": m.get("generated"),
        },
    }
    tpl = (ROOT / "pipeline" / "lists_template.html").read_text(encoding="utf-8")
    out = finish_page(tpl, payload)
    (OUT / "lists.html").write_text(out, encoding="utf-8")
    sizes = ", ".join(f"{k} {len(v)}" for k, v in rows.items())
    print(f"wrote {OUT / 'lists.html'} ({round(len(out) / 1024)} KB): {sizes}")


if __name__ == "__main__":
    main()
