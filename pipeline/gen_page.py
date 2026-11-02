#!/usr/bin/env python3
"""Stage 10: render out/map.json into a self-contained interactive webpage."""
import json, pathlib, html
from htmlsafe import finish_page

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
INBOX = ROOT / "inbox" / "lists"
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

# Curated names keyed by a signature tag, not by cluster id.
# Integer ids reshuffle whenever the seed or synonym table moves.
NAME_BY_SIGNAL = {
    "inventory-management": "Store networks & physical distribution",
    "grocery-retail-operations": "Store networks & physical distribution",
    "store-network-management": "Store networks & physical distribution",
    "fraud-detection": "Money movement, risk & claims",
    "digital-banking": "Money movement, risk & claims",
    "claims-adjudication": "Money movement, risk & claims",
    "core-transaction-processing": "Money movement, risk & claims",
    "semiconductor-design": "Platforms, silicon & content systems",
    "semiconductor-fabrication": "Platforms, silicon & content systems",
    "saas-productivity-suite": "Platforms, silicon & content systems",
    "pharmaceutical-drug-development": "Molecules, barrels & regulated pipelines",
    "upstream-oil-and-gas": "Molecules, barrels & regulated pipelines",
    "revenue-management-and-pricing": "Perishable capacity & guest throughput",
    "quick-service-restaurant-operations": "Perishable capacity & guest throughput",
    "hotel-management-contracts": "Perishable capacity & guest throughput",
    "scheduled-passenger-air-service": "Perishable capacity & guest throughput",
    "electric-vehicle-development": "Engineered hardware & defense systems",
    "vehicle-manufacturing": "Engineered hardware & defense systems",
    "electronic-warfare": "Engineered hardware & defense systems",
    "management-consulting": "Advisory, assurance & systems integration",
    "audit-and-assurance": "Advisory, assurance & systems integration",
    "value-based-care": "Care delivery & population risk",
    "primary-care-network": "Care delivery & population risk",
    "clinical-care-delivery": "Care delivery & population risk",
    "program-management": "Built environment & infrastructure programs",
    "construction-management": "Built environment & infrastructure programs",
    "infrastructure-engineering": "Built environment & infrastructure programs",
    "theme-park-operations": "Destination entertainment & parks",
    "field-service-merchandising": "Field execution & administered programs",
    "competitive-pricing-intelligence": "Field execution & administered programs",
}


def cluster_name(c):
    for t in c.get("signature_tags") or []:
        if t in NAME_BY_SIGNAL:
            return NAME_BY_SIGNAL[t]
    tags = c.get("signature_tags") or []
    if tags:
        return " · ".join(t.replace("-", " ") for t in tags[:3])
    return f"Cluster {c['id']}"

def load_base():
    """The weekly reading. Images are not read here. A file in inbox/lists that
    is not named on a source is waiting for the next reading pass."""
    path = ROOT / "data" / "base.json"
    base = json.loads(path.read_text())
    sectors = base.get("sector_drift") or []
    ids = [s.get("id") for s in sectors]
    if len(ids) != len(set(ids)) or any(not i for i in ids):
        raise SystemExit("base.json: sector ids must be present and unique")
    idset = set(ids)
    bias = base.get("bias") or {}
    if not bias.get("include") or not bias.get("exclude") or not bias.get("clarifications"):
        raise SystemExit("base.json: bias needs include, exclude, and clarifications")
    sources = base.get("sources") or []
    source_ids = {s.get("id") for s in sources}
    if None in source_ids:
        raise SystemExit("base.json: every source needs an id")
    for s in sectors:
        for need in ("name", "was", "becoming", "companies"):
            if not s.get(need):
                raise SystemExit(f"base.json: sector {s.get('id')} missing {need}")
        unknown = [x for x in s.get("sources") or [] if x not in source_ids]
        if unknown:
            raise SystemExit(f"base.json: sector {s['id']} cites unknown sources {unknown}")
    for skill in base.get("skills") or []:
        if skill.get("sector") not in idset:
            raise SystemExit(f"base.json: skill cites unknown sector {skill.get('sector')}")
        if "inferred" not in skill or not skill.get("skill"):
            raise SystemExit(f"base.json: skill for {skill.get('sector')} needs text and inferred")
    for ns in base.get("non_sectors") or []:
        if not ns.get("name") or not ns.get("why"):
            raise SystemExit("base.json: a non-sector needs a name and a why")
    recorded = set()
    for s in sources:
        if s.get("file"):
            recorded.add(s["file"])
    pending = []
    if INBOX.exists():
        for p in sorted(INBOX.iterdir()):
            if not p.is_file() or p.suffix.lower() not in IMAGE_EXT:
                continue
            rel = p.relative_to(ROOT).as_posix()
            if rel not in recorded:
                pending.append(rel)
    base["pending"] = pending
    if pending:
        print(f"inbox: {len(pending)} unprocessed list(s) — the page is not current until a reading pass names them")
        for rel in pending:
            print(f"  {rel}")
    else:
        print("inbox: no unprocessed lists")
    return base


def main():
    m = json.loads((OUT / "map.json").read_text())
    base = load_base()
    st = m["stats"]

    companies = [{
        "s": c["slug"], "n": c["company"], "d": c.get("domain", ""),
        "c": c["cluster"], "sec": c["sector"], "secc": c.get("sector_claimed", ""),
        "mm": bool(c.get("sector_mismatch")),
        "lab": c.get("index_labels", [])[:2],
        "idx": c.get("seed_indexes", []),
        "t": c.get("tags", [])[:14],
        "f": list(c.get("families", {}).items())[:6],
        "vc": c.get("value_chain", []), "dm": c.get("delivery_mode", []),
        "st": c.get("statements", [])[:7],
        "g": c.get("name_reality_gap", ""),
        "seg": c.get("segments", [])[:5],
        "cf": c.get("confidence"), "src": c.get("n_sources", 0),
        "nb": [{"n": x["company"], "s": x["slug"], "v": x["sim"]} for x in c.get("neighbors", [])[:6]],
    } for c in m["companies"]]

    expansion = m.get("expansion", [])
    off_by = {}
    for r in expansion:
        off_by.setdefault(r["cluster"], []).append({
            "n": r["company"], "s": "off-" + html.escape(r["company"]).lower().replace(" ", "-")[:48],
        })

    payload = {
        "stats": st,
        "clusters": [{
            "id": c["id"], "name": cluster_name(c),
            "size": c["size"], "sig": c["signature_tags"][:8],
            "fams": c["top_families"][:5], "vc": c["value_chain"], "dm": c["delivery_mode"],
            "labels": c["index_labels"][:8], "nlabels": c["distinct_index_labels"],
            "sectors": list(c.get("sector_mix", {}).items())[:5],
            "sim": c["mean_internal_sim"], "members": c["members"],
            "off": [x["n"] for x in off_by.get(c["id"], [])],
            "offn": len(off_by.get(c["id"], [])),
        } for c in m["clusters"]],
        "companies": companies,
        "op_twins": m.get("op_twins", [])[:26],
        "hidden": [h for h in m.get("hidden_employers", []) if h.get("name_reality_gap")],
        "mismatch": m.get("sector_mismatches", [])[:50],
        "expansion": [{
            "s": "off-" + str(i), "n": r["company"], "d": r.get("domain", ""),
            "c": r["cluster"], "t": r.get("matched_capabilities") or [],
            "ev": r.get("activity_evidence", ""), "why": r.get("why_off_index", ""),
            "u": r.get("source_url", ""), "cf": r.get("confidence"),
        } for i, r in enumerate(expansion)],
        "newcos": [{
            "s": r["slug"], "n": r["company"], "d": r.get("domain", ""),
            "c": r["cluster"], "t": r.get("matched_capabilities") or [],
            "yc": r.get("yc_label", ""), "yr": r.get("founded"),
            "bt": r.get("batch", ""),
            "ev": r.get("activity_evidence", ""), "br": r.get("bridge", ""),
            "u": r.get("source_url", ""), "cf": r.get("confidence"),
            "nb": r.get("neighbors") or [],
        } for r in m.get("newcos") or []],
        "unbundle": m.get("unbundle") or [],
        "coverage": m.get("expansion_coverage", []),
        "ladders": m.get("ladders", [])[:6],
        "portable": m.get("portable_capabilities", [])[:24],
        "scarce": m.get("concentration_scarce", [])[:24],
        "common": m.get("concentration_common", [])[:20],
        "base": base,
    }
    tpl = (ROOT / "pipeline" / "page_template.html").read_text()
    out = finish_page(tpl, payload)
    (OUT / "orgmap.html").write_text(out, encoding="utf-8")
    print(f"wrote {OUT/'orgmap.html'} ({round(len(out)/1024)} KB)")

if __name__ == "__main__":
    main()
