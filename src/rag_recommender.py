"""Local retrieval-augmented recommendations and quality checks."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from typing import Dict, List, Optional, Sequence, Tuple

from .recommender import RankingStrategy, recommend_songs


_STOP_WORDS = {
    "a", "an", "and", "for", "i", "in", "me", "of", "on", "or", "the",
    "to", "with", "songs", "song", "music", "tracks", "track", "that",
    "some", "please", "like", "want", "find",
}

DEFAULT_QUERY_EXPANSIONS_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "query_expansions.json"
)

_UNSUPPORTED_CONSTRAINTS = {
    "explicit": "The catalog has no explicit-lyrics field, so this cannot be verified.",
    "clean": "The catalog has no lyrics or content-rating field, so clean lyrics cannot be verified.",
}


@dataclass(frozen=True)
class RetrievedSong:
    song: Dict
    relevance: float
    evidence: Tuple[str, ...]


@dataclass(frozen=True)
class Recommendation:
    song: Dict
    score: float
    explanation: str
    retrieval_score: float
    evidence: Tuple[str, ...]


@dataclass(frozen=True)
class RecommendationResult:
    query: str
    expanded_terms: Tuple[str, ...]
    preferences: Dict
    retrieved: Tuple[RetrievedSong, ...]
    recommendations: Tuple[Recommendation, ...]
    warnings: Tuple[str, ...]


@dataclass(frozen=True)
class QualityReport:
    passed: bool
    deterministic: bool
    grounded: bool
    unique_songs: bool
    relevant_rate: float
    artist_diversity: float


def _tokens(text: str) -> set:
    return {
        token for token in re.findall(r"[a-z0-9]+", text.lower())
        if token not in _STOP_WORDS
    }


def load_query_expansions(path: Optional[str] = None) -> Dict[str, Tuple[str, ...]]:
    """Load and validate the curated query vocabulary used by retrieval."""
    vocabulary_path = Path(path) if path else DEFAULT_QUERY_EXPANSIONS_PATH
    try:
        with vocabulary_path.open(encoding="utf-8") as vocabulary_file:
            raw_expansions = json.load(vocabulary_file)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not load query vocabulary {vocabulary_path}: {error}") from error

    if not isinstance(raw_expansions, dict):
        raise ValueError("Query vocabulary must be a JSON object of phrases to term lists.")

    expansions = {}
    for phrase, terms in raw_expansions.items():
        if (
            not isinstance(phrase, str)
            or not phrase.strip()
            or not isinstance(terms, list)
            or not terms
            or any(not isinstance(term, str) or not term.strip() for term in terms)
        ):
            raise ValueError("Each query-vocabulary entry needs a phrase and a non-empty list of terms.")
        expansions[phrase.strip().lower()] = tuple(term.strip().lower() for term in terms)
    return expansions


def _query_terms(query: str, query_expansions: Dict[str, Sequence[str]]) -> set:
    terms = _tokens(query)
    lowered = query.lower()
    for phrase, expansions in query_expansions.items():
        if phrase in lowered:
            for expansion in expansions:
                terms.update(_tokens(expansion))
    return terms


def _song_fields(song: Dict) -> List[Tuple[str, str]]:
    energy = float(song["energy"])
    energy_label = "low energy" if energy < 0.4 else "medium energy" if energy < 0.75 else "high energy"
    acousticness = float(song["acousticness"])
    acoustic_label = "acoustic" if acousticness >= 0.6 else "electric"
    return [
        ("title", str(song["title"])),
        ("artist", str(song["artist"])),
        ("genre", str(song["genre"])),
        ("mood", str(song["mood"])),
        ("mood tag", " ".join(song["mood_tags"])),
        ("vocal style", str(song["vocal_style"])),
        ("lyrical theme", str(song["lyrical_theme"])),
        ("energy", energy_label),
        ("sound", acoustic_label),
    ]


def retrieve_songs(
    query: str,
    songs: Sequence[Dict],
    limit: int = 10,
    query_expansions: Optional[Dict[str, Sequence[str]]] = None,
) -> List[RetrievedSong]:
    """Retrieve catalog entries by weighted term overlap and return matching evidence."""
    if not query.strip():
        raise ValueError("Enter a search query to retrieve music.")
    if limit < 1:
        raise ValueError("Retrieval limit must be at least one.")

    expansions = query_expansions if query_expansions is not None else load_query_expansions()
    terms = _query_terms(query, expansions)
    documents = [_song_fields(song) for song in songs]
    document_tokens = [
        set().union(*(_tokens(value) for _, value in fields))
        for fields in documents
    ]
    document_frequency = {
        term: sum(term in tokens for tokens in document_tokens)
        for term in terms
    }

    results = []
    for song, fields, tokens in zip(songs, documents, document_tokens):
        matched = terms & tokens
        if not matched:
            continue
        relevance = sum(
            math.log(1 + (len(songs) + 0.5) / (document_frequency[term] + 0.5))
            for term in sorted(matched)
        )
        evidence = tuple(
            f"{label}: {value}"
            for label, value in fields
            if _tokens(value) & terms
        )
        results.append(RetrievedSong(song, relevance, evidence))

    results.sort(key=lambda result: (-result.relevance, result.song["id"]))
    return results[:limit]


def _preferences_from_query(
    query: str,
    songs: Sequence[Dict],
    base_preferences: Dict,
    query_expansions: Dict[str, Sequence[str]],
) -> Dict:
    preferences = dict(base_preferences)
    lowered = query.lower()
    query_terms = _query_terms(query, query_expansions)

    genres = sorted({str(song["genre"]) for song in songs}, key=len, reverse=True)
    matching_genre = next((genre for genre in genres if genre.lower() in lowered), None)
    if matching_genre:
        preferences["favorite_genre"] = matching_genre

    moods = sorted({str(song["mood"]) for song in songs}, key=len, reverse=True)
    matching_mood = next((mood for mood in moods if mood.lower() in lowered), None)
    if not matching_mood and ("upbeat" in lowered or "cheerful" in lowered):
        matching_mood = next((mood for mood in moods if mood == "happy"), None)
    if not matching_mood and any(term in lowered for term in ("relax", "calm")):
        matching_mood = next((mood for mood in moods if mood == "chill"), None)
    if not matching_mood and "study" in lowered:
        matching_mood = next((mood for mood in moods if mood == "focused"), None)
    if matching_mood:
        preferences["favorite_mood"] = matching_mood

    if any(term in lowered for term in ("workout", "gym", "high-energy", "high energy", "energetic", "intense")):
        preferences["target_energy"] = 0.9
    elif any(term in lowered for term in ("chill", "calm", "relax", "low-energy", "low energy", "study")):
        preferences["target_energy"] = 0.35

    if "acoustic" in lowered or "unplugged" in lowered:
        preferences["likes_acoustic"] = True
    elif "electric" in lowered or "non-acoustic" in lowered:
        preferences["likes_acoustic"] = False

    available_tags = {tag for song in songs for tag in song["mood_tags"]}
    matching_tags = sorted(tag for tag in available_tags if _tokens(tag) & query_terms)
    if matching_tags:
        preferences["preferred_mood_tags"] = matching_tags

    return preferences


def _intent_constraints(query: str, songs: Sequence[Dict]) -> List[Tuple[str, set]]:
    lowered = query.lower()
    constraints = []
    genres = {str(song["genre"]) for song in songs}
    requested_genres = {genre for genre in genres if genre.lower() in lowered}
    if requested_genres:
        constraints.append(("genre", requested_genres))

    moods = {str(song["mood"]) for song in songs}
    requested_moods = {mood for mood in moods if mood.lower() in lowered}
    requested_tags = set()
    if "upbeat" in lowered or "cheerful" in lowered:
        requested_moods.update({"happy", "hopeful", "playful"})
        requested_tags.update({"uplifting", "joyful", "bright"})
    if "relax" in lowered or "calm" in lowered:
        requested_moods.update({"chill", "relaxed"})
        requested_tags.update({"calm", "reflective", "peaceful"})
    if requested_moods or requested_tags:
        constraints.append(("mood", requested_moods | requested_tags))

    if any(term in lowered for term in ("workout", "gym", "high-energy", "high energy", "energetic")):
        constraints.append(("high_energy", set()))
    elif any(term in lowered for term in ("chill", "calm", "relax", "low-energy", "low energy", "study")):
        constraints.append(("low_energy", set()))

    if "acoustic" in lowered or "unplugged" in lowered:
        constraints.append(("acoustic", set()))
    elif "electric" in lowered or "non-acoustic" in lowered:
        constraints.append(("electric", set()))
    return constraints


def _intent_match(song: Dict, constraints: Sequence[Tuple[str, set]]) -> float:
    if not constraints:
        return 1.0
    matches = 0
    for constraint, values in constraints:
        matched = True
        if constraint == "genre":
            matched = song["genre"] in values
        elif constraint == "mood":
            matched = song["mood"] in values or bool(set(song["mood_tags"]) & values)
        elif constraint == "high_energy":
            matched = float(song["energy"]) >= 0.75
        elif constraint == "low_energy":
            matched = float(song["energy"]) <= 0.5
        elif constraint == "acoustic":
            matched = float(song["acousticness"]) >= 0.6
        elif constraint == "electric":
            matched = float(song["acousticness"]) <= 0.4
        matches += matched
    return matches / len(constraints)


def recommend_for_query(
    query: str,
    songs: Sequence[Dict],
    base_preferences: Dict,
    k: int = 5,
    strategy: Optional[RankingStrategy] = None,
    retrieval_limit: int = 10,
    query_expansions: Optional[Dict[str, Sequence[str]]] = None,
) -> RecommendationResult:
    """Retrieve relevant catalog context, then rank only those retrieved songs."""
    if k < 0:
        raise ValueError("Recommendation count cannot be negative.")
    expansions = query_expansions if query_expansions is not None else load_query_expansions()
    retrieved = retrieve_songs(
        query,
        songs,
        limit=max(k, retrieval_limit),
        query_expansions=expansions,
    )
    if not retrieved:
        raise ValueError("No songs in the catalog match that query. Try a genre, mood, artist, or song feature.")

    preferences = _preferences_from_query(query, songs, base_preferences, expansions)
    expanded_terms = tuple(sorted(_query_terms(query, expansions) - _tokens(query)))
    ranked = recommend_songs(
        preferences,
        [result.song for result in retrieved],
        k=k,
        strategy=strategy,
    )
    retrieval_by_id = {result.song["id"]: result for result in retrieved}
    recommendations = tuple(
        Recommendation(
            song=song,
            score=score,
            explanation=explanation,
            retrieval_score=retrieval_by_id[song["id"]].relevance,
            evidence=retrieval_by_id[song["id"]].evidence,
        )
        for song, score, explanation in ranked
    )
    warnings = []
    lowered = query.lower()
    for constraint, warning in _UNSUPPORTED_CONSTRAINTS.items():
        if constraint in lowered:
            warnings.append(warning)

    return RecommendationResult(
        query=query,
        expanded_terms=expanded_terms,
        preferences=preferences,
        retrieved=tuple(retrieved),
        recommendations=recommendations,
        warnings=tuple(warnings),
    )


def evaluate_recommendation_quality(
    result: RecommendationResult,
    repeated_result: RecommendationResult,
) -> QualityReport:
    """Measure repeatability, retrieval grounding, relevance, and artist variety."""
    result_ids = [item.song["id"] for item in result.recommendations]
    repeated_ids = [item.song["id"] for item in repeated_result.recommendations]
    retrieved_ids = {item.song["id"] for item in result.retrieved}
    unique_songs = len(result_ids) == len(set(result_ids))
    deterministic = (
        result_ids == repeated_ids
        and [item.score for item in result.recommendations]
        == [item.score for item in repeated_result.recommendations]
    )
    grounded = all(
        item.song["id"] in retrieved_ids and item.evidence and item.explanation.strip()
        for item in result.recommendations
    )
    constraints = _intent_constraints(result.query, [item.song for item in result.retrieved])
    relevant_rate = (
        sum(_intent_match(item.song, constraints) for item in result.recommendations) / len(result_ids)
        if result_ids else 1.0
    )
    artists = {item.song["artist"] for item in result.recommendations}
    artist_diversity = len(artists) / len(result_ids) if result_ids else 1.0
    passed = (
        bool(result_ids)
        and deterministic
        and grounded
        and unique_songs
        and relevant_rate >= 0.6
        and artist_diversity >= 0.6
    )
    return QualityReport(
        passed=passed,
        deterministic=deterministic,
        grounded=grounded,
        unique_songs=unique_songs,
        relevant_rate=relevant_rate,
        artist_diversity=artist_diversity,
    )
