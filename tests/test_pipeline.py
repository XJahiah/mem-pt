"""Offline tests. All writable experiments are redirected to temporary folders."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.utils import io
from src.rollout.score import extract
from src.rollout.split_bank import bank
from src.rollout.generate import batches
from src.generation.quality_check import split_pair
from src.memory.extract import teacher
from src.evaluation.compare import changes
from src.sft.prepare_dataset import prepare, inputs, schedule


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        override = patch.object(io, "RUNS", self.root)
        override.start()
        self.addCleanup(override.stop)

    def test_bank_boundaries(self):
        hits = [0, 7, 8, 15, 16, 23, 24, 32]
        self.assertEqual([bank(v) for v in hits], [1, 1, 2, 2, 3, 3, 4, 4])
        with self.assertRaises(ValueError):
            bank(33)

    def test_preserve_extraction_rules(self):
        self.assertEqual(extract("step 17\n#### 1,920")[0], "1.92E+3")
        self.assertEqual(extract(r"\boxed{72}")[0], "72")
        self.assertIsNone(extract("step 45 without a final answer")[0])
        self.assertIsNone(extract("#### 2:00 pm")[0])

    def test_reject_overwrite_and_path_escape(self):
        for name in ("../data", "exp00_base", "EXP04_FULL_LR1E5", "nested/run", ""):
            with self.assertRaises(ValueError):
                io.run_dir(name, new=True)
        f = self.root / "result.json"
        io.save(f, {"n": 1})
        with self.assertRaises(ValueError):
            io.save(f, {"n": 2})
        self.assertEqual(io.load(f), {"n": 1})

    @unittest.skipUnless((io.DATA / "raw").is_dir(), "Requires the local GSM8K snapshot")
    def test_prepare_and_resume(self):
        cfg = io.config("sft")
        cfg["experiment_name"] = "test_lr"
        cfg["training"]["lr"] = 5e-6
        path = self.root / "trial.yaml"
        io.save(path, cfg)
        self.assertEqual(prepare(path, dry_run=True)[1]["steps"], 936)
        self.assertFalse((self.root / "test_lr").exists())
        name, plan = prepare(path)
        self.assertEqual(prepare(path), (name, plan))
        self.assertEqual((plan["steps"], plan["warmup_steps"]), (936, 47))
        dest, train, _ = inputs(name)
        self.assertEqual(train["lr"], 5e-6)
        self.assertEqual(schedule(727, train), (92, 5))
        self.assertEqual(schedule(803, train), (102, 6))
        self.assertEqual(io.sha(dest / "train.jsonl"), io.sha(io.DATA / "sft/full.jsonl"))
        cfg["training"]["lr"] = 1e-5
        io.save(path, cfg, replace=True)
        with self.assertRaises(ValueError):
            prepare(path)

    @unittest.skipUnless((io.DATA / "banks").is_dir(), "Requires reviewed Bank 1 data")
    def test_no_generation_on_preview(self):
        with patch("src.memory.extract.completion", side_effect=AssertionError("API call")):
            self.assertEqual(teacher("memory", "teacher_demo", "15"), 1)
            self.assertEqual(teacher("group", "teacher_demo"), 1)
            self.assertEqual(teacher("generate", "teacher_demo", "G15"), 1)
        prompts = self.root / "teacher_demo/teacher/prompts"
        self.assertEqual(
            io.sha(prompts / "G15.md"), io.load(io.CONFIG / "approved.json")["generation"]["G15"]
        )

    def test_contrast_must_change_condition(self):
        with self.assertRaises(ValueError):
            split_pair(
                "She sold 10 hats. What is her profit?", "She sold 11 hats. What is her profit?"
            )

    def test_changes_are_paired(self):
        a = [{"correct": True}, {"correct": False}, {"correct": False}]
        b = [{"correct": False}, {"correct": True}, {"correct": True}]
        delta = changes(a, b)
        self.assertEqual((delta["gains"], delta["losses"], delta["net"]), (2, 1, 1))

    def test_rollout_resumes_without_regeneration(self):
        source = self.root / "raw/train.jsonl"
        io.write(source, io.jsonl([dict(question="6 x 12?", answer="#### 72")]))

        class FakeLLM:
            def __init__(self, **kw):
                pass

            def get_tokenizer(self):
                return SimpleNamespace(apply_chat_template=lambda *a, **kw: "prompt")

            def generate(self, prompts, params, **kwargs):
                return [
                    SimpleNamespace(
                        outputs=[
                            SimpleNamespace(
                                index=k, text="#### 72", token_ids=[1], finish_reason="stop"
                            )
                            for k in range(params[0].n)
                        ]
                    )
                ]

        fake = SimpleNamespace(LLM=FakeLLM, SamplingParams=SimpleNamespace)
        with (
            patch.dict(sys.modules, {"vllm": fake}),
            patch("src.rollout.generate.DATA", self.root),
            patch("src.rollout.generate.base_path", return_value="stub"),
        ):
            for _ in range(2):
                batches(self.root, "train", {}, io.config("rollout"))
                fake.LLM = None
        self.assertEqual(io.load(self.root / "train_summary.json")["total"], 32)
        self.assertEqual(io.load(self.root / "train_summary.json")["groups"], {"[75,100]": 1})


if __name__ == "__main__":
    unittest.main()
