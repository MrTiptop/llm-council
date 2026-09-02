# MrTiptop
"""Unit tests for ranking parsing and aggregation (no API required)."""

import unittest

from backend.council import parse_ranking_from_text, calculate_aggregate_rankings


class TestParseRanking(unittest.TestCase):
    def test_numbered_final_ranking(self):
        text = """
Response A is detailed but vague.
Response B is accurate.
Response C is comprehensive.

FINAL RANKING:
1. Response C
2. Response A
3. Response B
"""
        self.assertEqual(
            parse_ranking_from_text(text),
            ["Response C", "Response A", "Response B"],
        )

    def test_case_insensitive_header(self):
        text = "Final Ranking:\n1. Response B\n2. Response A"
        self.assertEqual(
            parse_ranking_from_text(text),
            ["Response B", "Response A"],
        )

    def test_dedupes_duplicates(self):
        text = """
FINAL RANKING:
1. Response A
2. Response B
3. Response A
"""
        self.assertEqual(
            parse_ranking_from_text(text),
            ["Response A", "Response B"],
        )

    def test_fallback_without_header(self):
        text = "I prefer Response B over Response A and Response C."
        self.assertEqual(
            parse_ranking_from_text(text),
            ["Response B", "Response A", "Response C"],
        )

    def test_empty_input(self):
        self.assertEqual(parse_ranking_from_text(""), [])
        self.assertEqual(parse_ranking_from_text(None), [])


class TestAggregateRankings(unittest.TestCase):
    def test_average_rank_uses_parsed_ranking(self):
        label_to_model = {
            "Response A": "openai/gpt-test",
            "Response B": "google/gemini-test",
            "Response C": "anthropic/claude-test",
        }
        stage2 = [
            {
                "model": "openai/gpt-test",
                "ranking": "unused",
                "parsed_ranking": ["Response B", "Response A", "Response C"],
            },
            {
                "model": "google/gemini-test",
                "ranking": "unused",
                "parsed_ranking": ["Response B", "Response C", "Response A"],
            },
        ]
        aggregate = calculate_aggregate_rankings(stage2, label_to_model)
        self.assertEqual(aggregate[0]["model"], "google/gemini-test")
        self.assertEqual(aggregate[0]["average_rank"], 1.0)
        self.assertEqual(aggregate[0]["rankings_count"], 2)


if __name__ == "__main__":
    unittest.main()


class TestModelCatalogSearch(unittest.TestCase):
    def test_law_selects_legal_models(self):
        from backend.models_catalog import search_models
        result = search_models("law")
        self.assertEqual(result["genre"], "legal")
        self.assertTrue(result["selection"]["council_models"])
        top = result["matches"][0]
        self.assertIn("legal", top["focus"])
        self.assertGreaterEqual(top["focus"]["legal"], 8)

    def test_video_selects_video_models(self):
        from backend.models_catalog import search_models
        result = search_models("video")
        self.assertEqual(result["genre"], "video")
        self.assertTrue(any(m.get("focus", {}).get("video") for m in result["matches"]))
