"""Run a repeatable smoke evaluation against predefined music requests."""

from pathlib import Path

from .main import USER_PROFILES
from .recommender import load_songs
from .rag_recommender import (
    evaluate_recommendation_quality,
    load_query_expansions,
    recommend_for_query,
)


CASES = (
    (
        "workout pop",
        "upbeat high-energy pop for a workout",
        "High-Energy Pop",
        "Sunrise City",
    ),
    ("study lofi", "chill lofi for studying", "Chill Lofi", "Library Rain"),
    ("intense rock", "intense rock perseverance", "Deep Intense Rock", "Storm Runner"),
    ("custom vocabulary", "quiet productivity", "Chill Lofi", "Library Rain"),
)


def run_evaluation() -> bool:
    catalog_path = Path(__file__).resolve().parents[1] / "data" / "songs.csv"
    songs = load_songs(str(catalog_path))
    query_expansions = load_query_expansions()
    passed_cases = 0

    print("Case | Expected top result | Actual top result | Intent | Diversity | Result")
    for name, query, profile_name, expected_title in CASES:
        try:
            result = recommend_for_query(
                query,
                songs,
                USER_PROFILES[profile_name],
                query_expansions=query_expansions,
            )
            repeated = recommend_for_query(
                query,
                songs,
                USER_PROFILES[profile_name],
                query_expansions=query_expansions,
            )
        except ValueError as error:
            print(f"{name} | {expected_title} | unavailable | -- | -- | FAIL ({error})")
            continue

        quality = evaluate_recommendation_quality(result, repeated)
        actual_title = (
            result.recommendations[0].song["title"]
            if result.recommendations
            else "no recommendations"
        )
        passed = quality.passed and actual_title == expected_title
        if passed:
            passed_cases += 1
        status = "PASS" if passed else "FAIL"
        print(
            f"{name} | {expected_title} | {actual_title} | "
            f"{quality.relevant_rate:.0%} | {quality.artist_diversity:.0%} | {status}"
        )

    print(f"\nSummary: {passed_cases}/{len(CASES)} evaluation cases passed.")
    return passed_cases == len(CASES)


if __name__ == "__main__":
    if not run_evaluation():
        raise SystemExit(1)
