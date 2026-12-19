import unittest
from dataclasses import replace
from datetime import date, datetime, timezone

from vbp.intelligence_registry import (
    Alias, CanonicalTopic, CanonicalTopicRegistry, Source, SourceRegistry, Observation,
)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.source = Source("trends.rss", "google_trends", "UNVERIFIED", "not_approved",
                             ("BR",), ("pt-BR",))
        self.today = date(2026, 12, 19)
        self.topic = CanonicalTopic("dead-sea-scrolls", "Ancient manuscripts", (
            Alias("pt-BR", "Manuscritos do Mar Morto"), Alias("en", "Dead Sea Scrolls"),
            Alias("es", "Manuscritos del Mar Muerto"), Alias("zh-CN", "死海古卷"),
            Alias("ru", "Свитки Мёртвого моря"),
        ), "synthetic test fixture")

    def test_unverified_source_is_ineligible(self):
        self.assertFalse(self.source.scoring_eligible(as_of=self.today, country="BR", locale="pt-BR"))

    def test_review_cost_quota_and_market(self):
        source = replace(self.source, classification="OFFICIAL_FREE", policy="cross_source_composable",
                         endpoint_reference="public endpoint", terms_reference="terms", license_reference="license",
                         review_reference="fixture review", reviewed_until=self.today,
                         quota_per_day=10, cost_ceiling_microusd=0)
        def eligible(s, **kwargs):
            return s.scoring_eligible(**({"as_of": self.today, "country": "BR", "locale": "pt-BR"} | kwargs))
        self.assertTrue(eligible(source))
        self.assertFalse(eligible(source, country="US"))
        self.assertFalse(eligible(source, as_of=date(2026, 12, 20)))
        self.assertFalse(eligible(replace(source, cost_ceiling_microusd=None)))
        self.assertFalse(eligible(replace(source, quota_per_day=0)))
        self.assertFalse(eligible(replace(source, license_reference=None)))
        self.assertFalse(eligible(replace(source, policy="isolated")))

    def test_isolation_and_validation(self):
        with self.assertRaises(ValueError):
            replace(self.source, provider_id="youtube_api", policy="cross_source_composable")
        with self.assertRaises(ValueError):
            replace(self.source, quota_per_day=True)
        with self.assertRaises(ValueError):
            SourceRegistry([self.source, self.source])
        self.assertIsNone(SourceRegistry([self.source]).get("unknown"))

    def test_five_languages_one_id(self):
        registry = CanonicalTopicRegistry([self.topic])
        for alias in self.topic.aliases:
            result = registry.resolve(alias.label, alias.locale)
            self.assertEqual(result["status"], "MATCHED")
            self.assertEqual(result["topic_id"], self.topic.topic_id)
        self.assertEqual(registry.resolve(" DEAD   SEA SCROLLS ", "en")["topic_id"], self.topic.topic_id)
        self.assertEqual(registry.resolve("Dead Sea", "en")["status"], "UNRESOLVED")
        self.assertEqual(registry.resolve("Dead Sea Scrolls", "es")["status"], "UNRESOLVED")

    def test_collision_and_negative_context(self):
        other = CanonicalTopic("other-topic", "A fictional unrelated name", (
            Alias("en", "Dead Sea Scrolls"),
        ), "synthetic test fixture", (Alias("en", "ancient manuscripts"),))
        registry = CanonicalTopicRegistry([other, self.topic])
        result = registry.resolve("Dead Sea Scrolls", "en")
        self.assertEqual(result["status"], "AMBIGUOUS")
        self.assertIsNone(result["topic_id"])
        result = registry.resolve("Dead Sea Scrolls", "en", context="ancient manuscripts")
        self.assertEqual(result["topic_id"], self.topic.topic_id)
        self.assertEqual(result["excluded_ids"], ["other-topic"])

    def test_observation_preserves_missing_value_and_comparability(self):
        observation = Observation("trends.rss", "topic", "BR", "pt-BR", "interest",
                                  "relative_index", self.today, self.today,
                                  datetime(2026, 12, 19, tzinfo=timezone.utc), "a" * 64,
                                  None, "unknown", "export-1", "day")
        self.assertIsNone(observation.value)
        self.assertNotEqual(observation.comparable_series(),
                            replace(observation, country="US").comparable_series())
        self.assertNotEqual(observation.comparable_series(),
                            replace(observation, series_id="export-2").comparable_series())
        with self.assertRaises(ValueError):
            replace(observation, value=float("nan"))
        with self.assertRaises(ValueError):
            replace(observation, collected_at=datetime(2026, 12, 19))

    def test_duplicate_topic_and_alias_rejected(self):
        with self.assertRaises(ValueError):
            CanonicalTopicRegistry([self.topic, self.topic])
        with self.assertRaises(ValueError):
            replace(self.topic, aliases=(Alias("en", "Topic"), Alias("en", " topic ")))


if __name__ == "__main__":
    unittest.main()
