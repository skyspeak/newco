# Activity Map

An organizational map of US employers built on **what firms actually do**, not the industry label a ranking slapped on them.

The distinctive finding is narrower than “startups map to industries.” After splitting conglomerates into lines of work, a 2026 firm is placed on an incumbent **only if they share two canonical capability tags**. One overlapping word (claims, fulfillment, silicon) is treated as a coincidence. Under that rule, some newcos attach to a named desk inside a ticker (Martini → Disney · Entertainment). Others attach to an unsplit firm that still holds the leftover tags (Copperlane → Rocket). Some attach to neither.

Best-places-to-work indexes describe Amazon as "Software Development" and Hilton as hospitality. Activity evidence shows a fulfillment network plus a cloud utility in one case, and a room-night machine in the other. The rest of the map is the same work, found off those lists, clustered by capability rather than NAICS.

The interactive map is generated at `out/orgmap.html`.

## Pipeline

```
seed/seed_raw.csv          1. dedupe      seed/companies.json
profiles/*.json            2. validate    schema + privacy gate
profiles + seed            3. normalize   canonical tags / families / tokens
out/normalized.json        4. build       similarity, clusters, wedges
expansion/cluster_*.json   5. expand      off-index existence proof
profiles/*.json            6. lines       explode tickers → out/lines.json
newcos/*.json              7. bridge      2025–26 firms ↔ line-of-work nodes
out/map.json + template    8. page        out/orgmap.html
```

Extraction of new profiles is **not** in the runner. A person or agent reads sources against `schema.md` and writes one JSON file per firm. The pipeline only accepts profiles that already exist on disk — fabricated records poison the graph.

```bash
python3 -m pip install -r requirements.txt
make test
make map          # or: python3 pipeline/run.py --fail-on-scrub
```

Resume from a later stage with `python3 pipeline/run.py --from normalize`. Open `out/orgmap.html` in a browser.

Unbundle and the newco bridge share one artifact. `make map` explodes conglomerates into line-of-work nodes (`out/lines.json`), then places 2025–26 incorporations on those lines rather than on smeared tickers.

```bash
make poc          # writes out/lines.json and out/poc_unbundle.html
make bridge       # reads lines.json; writes out/poc_bridge.html
```

## Contract

Every profile must satisfy `schema.md`. Hard rules:

- Firm-level only. No person names, titles attached to people, emails, phones.
- Every activity statement traces to a source URL you actually read.
- Capability tags are an emergent vocabulary, not NAICS. Shared tags *are* the graph edges.
- `value_chain` and `delivery_mode` are closed vocabularies.
- Partial records are allowed. Invented records are not.

`pipeline/validate.py` enforces the contract. CI fails the build on hard violations or a privacy-scrub hit.

## Layout

```
seed/          composite best-places indexes (CSV → one row per company)
profiles/      147 extracted activity profiles (the map's input)
expansion/     off-index firms per activity cluster (existence proof, search-capped)
newcos/        2025–26 incorporation cohort, tagged in the map vocabulary
pipeline/      stages + page template
out/           map.json, lines.json, orgmap.html, poc_bridge.html, poc_unbundle.html
tests/         privacy, sector voting, tag canonicalization, schema
schema.md      the only structure allowed into the map
```

## What the map measures

Sectors are assigned two ways and **never used to build the clusters**:

- `sector_claimed` — from the index's own industry label
- `sector_actual` — voted from the firm's extracted capability tags

Disagreement is a finding (the incumbent labelling error rate). Clustering is average-linkage on a blend of canonical tags, tag tokens, statement tokens, function mix, and delivery mode. Cluster names are assigned after the fact from tag lift.

## Base list

The Base tab on `out/orgmap.html` reads `data/base.json`. It keeps five sectors: the map clusters where a chart name meets a firm the map has already placed. The map itself still has 11 clusters. A fundraise list or a hot-companies screenshot does not invent a sixth sector.

Four parts, in this order:

1. Bias. The clusters are the sectors. Small businesses, solopreneurs, and shops that never raise are out. A tool or a job title is not a sector. AI is not a sector. One shared word is not a match.
2. Sector drift. What the 2026 rankings called the work, and what the cluster shows it is. Chart names appear as not placed unless the map has already placed them.
3. Skills. The cluster's staffed job families. Marked inferred. Not a salary, a headcount, or a job post.
4. Non-sectors. Names on a list that are not clusters. A model lab, a capital cycle, and the chart names the map does not attach.

The 12 Oct charts and the five 2026 rankings meet on Nvidia alone. The map keeps Nvidia in Platforms, silicon and content systems. The chart's grouping with CoreWeave, Groq, and Baseten is not a sector. The five sectors written from the charts alone are retired.

Drop a new screenshot in `inbox/lists`. The next reading pass updates `data/base.json`, placing a name only when the map's two-tag rule already places it. Then `python3 pipeline/gen_page.py` rebuilds the page. The generator does not read the image. It prints any screenshot that no source has named yet. A week with no new image does not rewrite the prose.

## License of the data

Seed rows come from publicly published 2026 employer rankings. Profiles were extracted from each firm's own about / 10-K / careers pages. Treat this as a research snapshot, not a commercial directory.
