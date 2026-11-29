# Model Card: Music Recommender Simulation

## 1. Model Name

**MusicTaster** — a classroom content-based music recommender.

## 2. Intended Use

This project demonstrates how song metadata and a listener profile can be used
to retrieve, rank, and explain recommendations. It is intended for learning
and experimentation, not as a production streaming or behavioral-profiling
system.

## 3. How the System Works

Natural-language requests are matched against catalog fields using local
weighted term overlap and a curated query vocabulary stored separately in
`data/query_expansions.json`. The preference scorer ranks only retrieved songs,
and each result includes matched catalog evidence and a score explanation.
Balanced, Genre-First, and Mood-First strategies are available. A repeat-artist
penalty encourages variety.

This system is deterministic software; it does not use a trained model or
generative language model. Its runtime checks repeat a request and measure
ranking consistency, evidence grounding, query-intent alignment, duplicate
songs, and artist diversity.

## 4. Data

The local CSV contains 18 illustrative songs with genre, mood, energy, tempo,
valence, danceability, acousticness, popularity, release decade, mood tags,
vocal style, and lyrical theme. A second local source,
`data/query_expansions.json`, maps common phrases to those catalog terms. The
catalog has no real listening history, verified popularity data, lyrics, or
content ratings.

## 5. Strengths

- Results are grounded in visible catalog fields and include score reasons.
- Retrieval changes which songs are eligible for ranking.
- The app runs offline and does not require user history or an external API.
- Automated checks make inconsistent or poorly aligned results visible.

## 6. Limitations, Bias, and Potential Misuse

### Limitations and biases

The catalog is small and its popularity values are illustrative. Exact term
matching and a limited synonym map can miss a request or retrieve songs that
match only part of it. Energy has substantial weight and can outweigh genre
or mood. Artist variety is encouraged, but this does not ensure fair exposure
for artists or genres. The system cannot determine whether metadata is true,
whether a person will like a recommendation, or whether a song has explicit
lyrics.

### Could the system be misused, and how should that be prevented?

If adapted for a larger service, its ranking could be tuned to steer listeners
toward commercially favored artists or repeatedly narrow their exposure. The
current project does not collect listening histories or personal identifiers,
and it shows the evidence behind each result. Those are limited safeguards,
not a guarantee against misuse. A real deployment should disclose ranking
criteria, validate metadata, audit exposure across artists and genres, avoid
sensitive-attribute targeting, and keep human review available. The app warns
when it cannot verify a constraint instead of claiming, for example, that
lyrics are clean.

## 7. Reliability Evaluation and What Surprised Me

### What was tested

The automated suite reports **17/17 tests passing**. It checks data loading,
ranking behavior, query-driven retrieval and preference overrides, the custom
vocabulary source, grounding, unsupported constraints, unmatched searches,
and recommendation quality. The standalone harness
(`python -m src.evaluate_recommender`) reports **4/4 predefined cases
passing**. At runtime, a result passes only if the repeated ranking is
identical, recommendations are unique and grounded, intent alignment is at
least 60%, and at least 60% of recommended artists are distinct.

Three sample requests passed: pop workout (60% intent alignment), chill lofi
(83%), and intense rock (67%). A request for “intense rock with determined
energy” received only 40% intent alignment and was marked `REVIEW`.

### What surprised me during testing?

I was surprised that “intense rock with determined energy” looked specific
but still produced a `REVIEW`: the small catalog and vocabulary rules
retrieved some songs that matched only one part of the request. I also found
that `quiet productivity` without vocabulary expansion retrieved only
“Glasshouse Waltz” because its artist is “The Quiet Atlas”; the added phrase
mapping instead retrieved seven candidates and ranked “Library Rain” first.
These results show that both false matches and missing matches are possible.
The runtime metrics are metadata-based proxies, not listener studies, and a
passing score does not prove that a person will like the results.

## 8. Future Work

Use a larger, verified catalog; validate profile ranges and metadata; improve
query understanding; and evaluate recommendations with consent-based user
feedback and artist-exposure audits. Add lyric or content-rating fields only
when they come from a reliable source.

## 9. Responsible-AI Reflection and Collaboration

### How I collaborated with AI

I used an AI coding assistant to brainstorm the retrieval-and-evaluation
approach and to help implement it. I reviewed the generated changes, ran the
test suite and example queries, and revised behavior when tests or outputs
exposed mismatches.

### Suggestion accepted

I accepted the suggestion to retrieve catalog entries before ranking and to
add reliability checks. I extended retrieval with a separate curated
vocabulary source and added a repeatable evaluation harness. Retrieval now
changes the candidate pool and exposes evidence; the checks make
repeatability, grounding, intent alignment, duplicates, and artist diversity
measurable.

### Suggestion not accepted as written

The initial proposal was to use a generative AI prompt to explain retrieved
songs. I did not add an external language model as proposed. With only 18
illustrative records, no verified lyrics, and no configured model service, a
generative explanation could imply facts the catalog does not support and
would add setup and credential requirements. I kept explanations
deterministic and tied to catalog fields instead. This improves
reproducibility and transparency but makes the system less flexible with
unfamiliar requests.
