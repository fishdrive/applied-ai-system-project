from pathlib import Path

import pytest

from src.main import USER_PROFILES
from src.recommender import load_songs
from src.rag_recommender import (
    evaluate_recommendation_quality,
    load_query_expansions,
    recommend_for_query,
    retrieve_songs,
)


@pytest.fixture
def catalog():
    path = Path(__file__).resolve().parents[1] / "data" / "songs.csv"
    return load_songs(str(path))


def test_query_retrieval_changes_candidate_pool_and_ranks_from_catalog(catalog):
    result = recommend_for_query(
        "chill lofi study",
        catalog,
        USER_PROFILES["High-Energy Pop"],
        k=3,
    )

    assert result.preferences["favorite_genre"] == "lofi"
    assert result.preferences["target_energy"] == 0.35
    assert result.recommendations
    retrieved_ids = {hit.song["id"] for hit in result.retrieved}
    assert all(item.song["id"] in retrieved_ids for item in result.recommendations)
    assert result.recommendations[0].song["genre"] == "lofi"
    assert any(hit.song["title"] == "Library Rain" for hit in result.retrieved)
    assert result.recommendations[0].evidence


def test_retrieval_exposes_which_catalog_fields_matched(catalog):
    retrieved = retrieve_songs("upbeat pop", catalog, limit=3)

    assert retrieved
    assert any("genre: pop" in hit.evidence for hit in retrieved)
    assert all(hit.relevance > 0 for hit in retrieved)


def test_custom_vocabulary_source_improves_retrieval(catalog):
    query = "quiet productivity"
    before_expansion = retrieve_songs(query, catalog, query_expansions={})
    result = recommend_for_query(
        query,
        catalog,
        USER_PROFILES["Chill Lofi"],
    )

    assert [hit.song["title"] for hit in before_expansion] == ["Glasshouse Waltz"]
    assert "concentration" in result.expanded_terms
    assert len(result.retrieved) > len(before_expansion)
    assert result.recommendations[0].song["title"] == "Library Rain"


def test_invalid_vocabulary_file_fails_with_a_clear_error(tmp_path):
    vocabulary_path = tmp_path / "query_expansions.json"
    vocabulary_path.write_text('{"workout": []}', encoding="utf-8")

    with pytest.raises(ValueError, match="non-empty list of terms"):
        load_query_expansions(str(vocabulary_path))


def test_query_intent_overrides_profile_without_synonym_conflicts(catalog):
    result = recommend_for_query(
        "upbeat high-energy pop for a workout",
        catalog,
        USER_PROFILES["Chill Lofi"],
    )

    assert result.preferences["favorite_genre"] == "pop"
    assert result.preferences["favorite_mood"] == "happy"
    assert result.preferences["target_energy"] == 0.9
    assert result.recommendations[0].song["genre"] == "pop"


def test_reliability_checks_report_repeatability_and_grounding(catalog):
    profile = USER_PROFILES["High-Energy Pop"]
    first = recommend_for_query("high energy pop happy", catalog, profile)
    second = recommend_for_query("high energy pop happy", catalog, profile)

    report = evaluate_recommendation_quality(first, second)

    assert report.passed
    assert report.deterministic
    assert report.grounded
    assert report.unique_songs
    assert report.relevant_rate >= 0.6
    assert report.artist_diversity >= 0.6


def test_unverifiable_lyrics_constraint_is_disclosed(catalog):
    result = recommend_for_query(
        "upbeat pop with no explicit lyrics",
        catalog,
        USER_PROFILES["High-Energy Pop"],
    )

    assert result.warnings
    assert "cannot be verified" in result.warnings[0]


def test_unmatched_query_does_not_return_unrelated_recommendations(catalog):
    with pytest.raises(ValueError, match="No songs in the catalog match"):
        recommend_for_query(
            "underwater music from mars",
            catalog,
            USER_PROFILES["High-Energy Pop"],
        )
