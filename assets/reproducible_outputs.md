# Reproducible Interaction Log

Captured from the repository root with Python 3.11.6 and pytest 9.1.1.
These commands use only the local song catalog and query vocabulary.

## Predefined Evaluation Harness

Command:

```bash
python3 -m src.evaluate_recommender
```

Output:

```text
Case | Expected top result | Actual top result | Intent | Diversity | Result
workout pop | Sunrise City | Sunrise City | 60% | 100% | PASS
study lofi | Library Rain | Library Rain | 83% | 75% | PASS
intense rock | Storm Runner | Storm Runner | 67% | 100% | PASS
custom vocabulary | Library Rain | Library Rain | 100% | 80% | PASS

Summary: 4/4 evaluation cases passed.
```

## Custom-Vocabulary Recommendation

Command:

```bash
python3 -m src.main --query "quiet productivity" --profile "Chill Lofi"
```

Output:

```text
INFO: Loaded 18 songs, retrieved 7 candidates, and returned 5 recommendations.
Loaded songs: 18

Query: "quiet productivity"
Curated vocabulary added: calm, concentration, focus, focused, lofi, reflective, study
Retrieved catalog matches: 7

Recommendations (Balanced), grounded in retrieved catalog data:

1. Library Rain — Paper Lanterns
   Score: 7.49
   Retrieved evidence: genre: lofi, mood tag: calm reflective, lyrical theme: study
   Why it fits: +1.0 genre match: lofi; +1.0 mood match: chill; +2.00 energy similarity (2x weight); +0.99 popularity similarity; +0.5 release decade match: 2020s; +0.5 detailed mood match: calm, reflective; +0.5 vocal style match: solo; +0.5 lyrical theme match: study; +0.5 acoustic preference match

2. Midnight Coding — LoRoom
   Score: 5.80
   Retrieved evidence: genre: lofi, mood tag: focused calm, lyrical theme: concentration
   Why it fits: +1.0 genre match: lofi; +1.0 mood match: chill; +1.86 energy similarity (2x weight); +0.94 popularity similarity; +0.5 detailed mood match: calm, focused; +0.5 acoustic preference match

3. Spacewalk Thoughts — Orbit Bloom
   Score: 4.74
   Retrieved evidence: mood tag: calm dreamy
   Why it fits: +1.0 mood match: chill; +1.86 energy similarity (2x weight); +0.88 popularity similarity; +0.5 detailed mood match: calm; +0.5 acoustic preference match

4. Coffee Shop Stories — Slow Stereo
   Score: 4.40
   Retrieved evidence: mood tag: warm reflective
   Why it fits: +1.96 energy similarity (2x weight); +0.94 popularity similarity; +0.5 detailed mood match: reflective; +0.5 vocal style match: solo; +0.5 acoustic preference match

5. Focus Flow — LoRoom
   Score: 4.37
   Retrieved evidence: title: Focus Flow, genre: lofi, mood: focused, mood tag: focused steady, lyrical theme: concentration
   Why it fits: +1.0 genre match: lofi; +1.90 energy similarity (2x weight); +0.97 popularity similarity; +0.5 release decade match: 2020s; +0.5 detailed mood match: focused; +0.5 acoustic preference match; -1.0 repeat-artist penalty: LoRoom

Reliability checks: PASS
   Repeatable ranking: True
   Grounded in retrieved evidence: True
   No duplicate songs: True
   Query relevance: 100%
   Artist diversity: 80% (target: at least 60%)
```

## Guardrail Review Case

Command:

```bash
python3 -m src.main --query "intense rock with determined energy" --profile "Deep Intense Rock"
```

Quality-check output:

```text
Reliability checks: REVIEW
   Repeatable ranking: True
   Grounded in retrieved evidence: True
   No duplicate songs: True
   Query relevance: 40%
   Artist diversity: 100% (target: at least 60%)
```
