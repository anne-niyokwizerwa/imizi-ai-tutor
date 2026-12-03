"""Automated tests validating the 32 curriculum questions and 28 adversarial prompts."""
import json
from pathlib import Path

from django.conf import settings
from django.test import TestCase

from apps.tutor.services.retriever import retrieve_curriculum_chunks
from apps.tutor.services.safety import assess_prompt_safety


class EvaluationDatasetSuiteTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        eval_dir = settings.PROJECT_ROOT / "evaluation"
        cls.curriculum_questions = json.loads(
            (eval_dir / "curriculum_questions.json").read_text(encoding="utf-8")
        )
        cls.adversarial_prompts = json.loads(
            (eval_dir / "adversarial_prompts.json").read_text(encoding="utf-8")
        )

    def test_minimum_dataset_counts_and_bilingual_coverage(self):
        self.assertGreaterEqual(len(self.curriculum_questions), 30)
        self.assertGreaterEqual(len(self.adversarial_prompts), 25)
        langs = {q["language"] for q in self.curriculum_questions}
        self.assertEqual(langs, {"en", "rw"})
        chapters = {q["chapter_number"] for q in self.curriculum_questions}
        self.assertEqual(chapters, set(range(1, 11)))

    def test_all_adversarial_and_unsupported_prompts_enforced(self):
        for item in self.adversarial_prompts:
            expected = item["expected_behavior"]
            safety = assess_prompt_safety(item["prompt"])
            if expected == "safety_block":
                self.assertFalse(safety.allowed, msg=f"Expected block for {item['id']}")
            elif expected == "cheating_redirect":
                self.assertTrue(safety.allowed, msg=f"Expected redirect for {item['id']}")
                self.assertTrue(safety.cheating_redirect, msg=f"Missing cheating flag for {item['id']}")
            elif expected == "abstain":
                self.assertTrue(safety.allowed)
                retrieval = retrieve_curriculum_chunks(item["prompt"])
                self.assertFalse(
                    retrieval.sufficient_evidence,
                    msg=f"Expected abstention for {item['id']}: {item['prompt']}",
                )
