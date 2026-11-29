# Music Recommender Simulation (MusicTaster)

## Original Project and Summary

**Music Recommender Simulation** is the original AI110 project developed across
Modules 1–3. Its original goal was to represent a small music catalog and listener taste profiles, score songs by matching their attributes, and explain the resulting rankings. It demonstrates a transparent content-based recommender and selectable ranking strategies; it is an educational simulation, not a production streaming service.

## What This Project Does

The app accepts a natural-language music request, retrieves relevant entries
from the local song catalog, and ranks those candidates for a listener. It
shows the catalog evidence and scoring reasons behind each recommendation,
then runs repeatability and quality checks. This retrieval-grounded workflow
demonstrates how looking up relevant information before ranking can make
recommendations more responsive and easier to inspect.

This is a small, offline recommender simulation. It uses deterministic
retrieval and scoring rather than a generative language model, and does not
require an API key or external service.

## Architecture Overview

The system diagram is in [`diagrams/architecture.mmd`](diagrams/architecture.mmd).
In short:

1. A human enters a request and optional starting taste profile.
2. The CLI interprets recognized preferences; the retriever searches
   [`data/songs.csv`](data/songs.csv), using the curated vocabulary in
   [`data/query_expansions.json`](data/query_expansions.json), and records
   matching evidence.
3. The preference scorer ranks only retrieved songs and produces explanations
   from their catalog features.
4. Runtime checks measure repeatability, evidence grounding, query-intent
   alignment, duplicate songs, and artist diversity.
5. The human reviews the results and can refine the request. The `pytest`
   suite separately checks retrieval, scoring, and quality-check behavior.

## Setup Instructions

**Prerequisites:** Python 3.10 or later. Run commands from the repository root.
The app uses only the Python standard library. [`requirements.txt`](requirements.txt)
pins `pytest` for tests.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.main --query "upbeat high-energy pop for a workout"
python -m src.evaluate_recommender
python -m pytest -q
```

### Windows PowerShell

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.main --query "upbeat high-energy pop for a workout"
python -m src.evaluate_recommender
python -m pytest -q
```

Use `python -m src.main --help` to see the available query and profile options.
For example, select a profile with
`--profile "Chill Lofi"`. The CLI logs catalog counts and rejected or
unsupported requests; unmatched searches return a clear error instead of
unrelated recommendations.

## Sample Interactions

These are excerpts from running the commands below against the included
18-song catalog. Each command prints matching evidence and score explanations;
the excerpts show the top results and quality summary.

### 1. Upbeat, high-energy pop

```bash
python -m src.main --query "upbeat high-energy pop for a workout"
```

```text
Top results:
1. Sunrise City — Neon Echo (7.26)
2. Rooftop Lights — Indigo Parade (5.65)
3. Gym Hero — Max Pulse (5.42)

Reliability checks: PASS
Query relevance: 60% | Artist diversity: 100%
```

### 2. Chill lofi for studying

```bash
python -m src.main --query "chill lofi for studying" --profile "Chill Lofi"
```

```text
Top results:
1. Library Rain — Paper Lanterns (6.99)
2. Midnight Coding — LoRoom (5.80)
3. Focus Flow — LoRoom (4.37)

Reliability checks: PASS
Query relevance: 83% | Artist diversity: 75%
```

### 3. Intense rock

```bash
python -m src.main --query "intense rock perseverance" --profile "Deep Intense Rock"
```

```text
Top results:
1. Storm Runner — Voltline (7.47)
2. Velvet Static — Iron Orchard (4.65)
3. Gym Hero — Max Pulse (4.37)

Reliability checks: PASS
Query relevance: 67% | Artist diversity: 100%
```

The app reports when a request cannot be checked against the data. For example,
the catalog contains no lyrics or content-rating field, so it warns that it
cannot verify “no explicit lyrics.”

## Optional RAG and Evaluation Enhancements

### Custom vocabulary source

The retriever now combines the song catalog with the separate
[`data/query_expansions.json`](data/query_expansions.json) vocabulary. The
curated entries expand natural-language phrases into catalog terms before
retrieval; the CLI prints the added terms so the expansion is inspectable.

**Before:** with expansions disabled, `quiet productivity` retrieved only
“Glasshouse Waltz,” because “quiet” appears in its artist name, The Quiet
Atlas. **After:** the curated phrase adds terms including `calm`, `focus`,
`concentration`, and `lofi`; retrieval returns seven candidates and ranks
“Library Rain” first (score 7.49). This improves this example but does not
eliminate false matches or replace human review.

### Repeatable evaluation harness

Run the predefined cases with:

```bash
python -m src.evaluate_recommender
```

The harness checks expected top recommendations and the runtime reliability
metrics for four requests. It prints per-case intent alignment and artist
diversity, a pass count, and exits unsuccessfully if any case fails.
Captured, reproducible command output is available in
[`assets/reproducible_outputs.md`](assets/reproducible_outputs.md).

## Design Decisions

- **Retrieve before ranking:** Local weighted term matching searches song
  titles, artists, genres, moods, tags, and other catalog fields. Curated
  expansions live in a separate JSON source so vocabulary can be extended
  without editing recommender code. Retrieval changes which songs are eligible
  for ranking rather than merely displaying search results beside unrelated
  recommendations.
- **Keep ranking explainable:** The existing preference scorer and Balanced,
  Genre-First, and Mood-First strategies remain in use. Each result includes
  matching evidence and a score breakdown, and a repeat-artist penalty
  encourages variety.
- **Prefer offline and reproducible behavior:** No model download, network
  access, or API credential is required. This makes setup and tests simpler,
  but the retriever is less flexible than embeddings or a language model and
  can miss unfamiliar wording.
- **Treat checks as guardrails, not proof:** The app repeats the request and
  measures repeatability, grounding, intent alignment, duplicates, and artist
  diversity. These checks do not prove that a person will like a song or that
  the catalog metadata is correct.

## Testing Summary

- **Automated tests:** `python -m pytest -q` — **17/17 passed**. Tests cover
  CSV loading, scoring, ranking strategies, retrieval, query overrides,
  unsupported constraints, unmatched requests, and quality checks.
- **Evaluation harness:** `python -m src.evaluate_recommender` — **4/4
  predefined cases passed**, including a custom-vocabulary case.
- **Runtime checks:** the app repeats each query and checks identical rankings,
  retrieved-evidence grounding, unique songs, at least 60% intent alignment,
  and at least 60% distinct artists.
- **Sample results:** pop workout — PASS (60% intent alignment); chill lofi —
  PASS (83%); intense rock — PASS (67%). The query “intense rock with
  determined energy” scored 40% and was correctly marked `REVIEW`.
- No human-evaluation study was conducted. These automated checks measure
  consistency and catalog-feature matches, not whether people like the songs;
  the catalog and its popularity values are illustrative rather than listener
  feedback.

### Guardrail example

This request retrieves plausible candidates but misses the 60% intent
alignment threshold, so the app flags the result for review:

```bash
python -m src.main --query "intense rock with determined energy" --profile "Deep Intense Rock"
```

```text
Query: "intense rock with determined energy"
Reliability checks: REVIEW
Query relevance: 40%
Repeatable ranking: True
Grounded in retrieved evidence: True
No duplicate songs: True
Artist diversity: 100% (target: at least 60%)
```

## Reflection

This project taught me that retrieval and ranking are separate problem-solving
steps: finding relevant catalog entries is not enough unless the ranking and
explanations use those entries. Deterministic scores and visible evidence make
the system easier to debug, but they do not guarantee that its metadata or
recommendations are correct. See [`model_card.md`](model_card.md) for the
responsible-AI and AI-collaboration reflection.
