"""
Command line runner for the Music Recommender Simulation.

Searches the local song catalog, ranks retrieved matches, and checks result quality.
"""

import argparse
import logging
from pathlib import Path

from .recommender import RANKING_STRATEGIES, load_songs
from .rag_recommender import (
    evaluate_recommendation_quality,
    load_query_expansions,
    recommend_for_query,
)

logger = logging.getLogger(__name__)

RANKING_MODE = "Balanced"
DEFAULT_QUERY = "high energy pop happy uplifting"

USER_PROFILES = {
    "High-Energy Pop": {
        "favorite_genre": "pop",
        "favorite_mood": "happy",
        "target_energy": 0.8,
        "likes_acoustic": False,
        "target_popularity": 80,
        "preferred_decade": 2020,
        "preferred_mood_tags": ["uplifting", "bright"],
        "preferred_vocal_style": "group",
        "preferred_lyrical_theme": "new beginnings",
    },
    "Chill Lofi": {
        "favorite_genre": "lofi",
        "favorite_mood": "chill",
        "target_energy": 0.35,
        "likes_acoustic": True,
        "target_popularity": 55,
        "preferred_decade": 2020,
        "preferred_mood_tags": ["calm", "reflective"],
        "preferred_vocal_style": "solo",
        "preferred_lyrical_theme": "study",
    },
    "Deep Intense Rock": {
        "favorite_genre": "rock",
        "favorite_mood": "intense",
        "target_energy": 0.9,
        "likes_acoustic": False,
        "target_popularity": 75,
        "preferred_decade": 2010,
        "preferred_mood_tags": ["determined", "intense"],
        "preferred_vocal_style": "group",
        "preferred_lyrical_theme": "perseverance",
    },
}


def main(argv=None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Retrieve and rank music from the local catalog.")
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help='Natural-language request, e.g. "upbeat high-energy pop for a workout"',
    )
    parser.add_argument(
        "--profile",
        choices=USER_PROFILES,
        default="High-Energy Pop",
        help="Starting taste profile; query details override matching preferences",
    )
    args = parser.parse_args(argv)

    catalog_path = Path(__file__).resolve().parents[1] / "data" / "songs.csv"
    try:
        songs = load_songs(str(catalog_path))
    except (OSError, KeyError, ValueError) as error:
        logger.error("Could not load the song catalog: %s", error)
        parser.exit(status=2, message=f"{parser.prog}: error: could not load song catalog\n")
    print(f"Loaded songs: {len(songs)}")

    try:
        query_expansions = load_query_expansions()
        result = recommend_for_query(
            args.query,
            songs,
            USER_PROFILES[args.profile],
            k=5,
            strategy=RANKING_STRATEGIES[RANKING_MODE],
            query_expansions=query_expansions,
        )
        repeated_result = recommend_for_query(
            args.query,
            songs,
            USER_PROFILES[args.profile],
            k=5,
            strategy=RANKING_STRATEGIES[RANKING_MODE],
            query_expansions=query_expansions,
        )
    except ValueError as error:
        logger.warning("Recommendation request rejected: %s", error)
        parser.error(str(error))

    logger.info(
        "Loaded %d songs, retrieved %d candidates, and returned %d recommendations.",
        len(songs),
        len(result.retrieved),
        len(result.recommendations),
    )
    print(f'\nQuery: "{result.query}"')
    if result.expanded_terms:
        print(f"Curated vocabulary added: {', '.join(result.expanded_terms)}")
    print(f"Retrieved catalog matches: {len(result.retrieved)}")
    print(f"\nRecommendations ({RANKING_MODE}), grounded in retrieved catalog data:")
    for rank, recommendation in enumerate(result.recommendations, start=1):
        song = recommendation.song
        print(f"\n{rank}. {song['title']} — {song['artist']}")
        print(f"   Score: {recommendation.score:.2f}")
        print(f"   Retrieved evidence: {', '.join(recommendation.evidence)}")
        print(f"   Why it fits: {recommendation.explanation}")

    for warning in result.warnings:
        logger.warning("%s", warning)
        print(f"\nConstraint note: {warning}")

    quality = evaluate_recommendation_quality(result, repeated_result)
    status = "PASS" if quality.passed else "REVIEW"
    print(f"\nReliability checks: {status}")
    print(f"   Repeatable ranking: {quality.deterministic}")
    print(f"   Grounded in retrieved evidence: {quality.grounded}")
    print(f"   No duplicate songs: {quality.unique_songs}")
    print(f"   Query relevance: {quality.relevant_rate:.0%}")
    print(f"   Artist diversity: {quality.artist_diversity:.0%} (target: at least 60%)")


if __name__ == "__main__":
    main()
