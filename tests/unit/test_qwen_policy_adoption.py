import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

from vietraglab.query_formula.qwen import LAST_CANDIDATE_POLICY


class PolicyAdoptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("adopt_query_policy", "eval/scripts/recovery/adopt_qwen_query_policy.py")
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def test_only_acceptance_policy_changes_are_compatible(self):
        old = {"model": "same", "prompt_sha256": "same", "dtype": "float32",
               "implementation_sha256": "old", "failure_policy": "strict"}
        new = {**old, "implementation_sha256": "new", "failure_policy": "last",
               "quality_failure_policy": LAST_CANDIDATE_POLICY}
        self.module.compatible_contracts(old, new)
        for key in ("model", "prompt_sha256", "dtype"):
            changed = copy.deepcopy(new)
            changed[key] = "different"
            with self.assertRaisesRegex(ValueError, "contract changed"):
                self.module.compatible_contracts(old, changed)

    def test_changed_generation_function_is_not_reusable(self):
        with tempfile.TemporaryDirectory() as temp:
            before, after = Path(temp) / "before.py", Path(temp) / "after.py"
            before.write_text("class QwenQueryReformulator:\n    def _load(self):\n        return 1\n    def _generate(self, query):\n        return query\n")
            after.write_text("class QwenQueryReformulator:\n    def _load(self):\n        return 1\n    def _generate(self, query):\n        return query + 'changed'\n")
            self.assertNotEqual(self.module.generation_functions(before), self.module.generation_functions(after))

    def test_install_is_idempotent_and_never_overwrites_changed_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.json"
            value = {"source_hash": "original", "sample": "known"}
            self.module.install(path, value)
            self.module.install(path, value)
            with self.assertRaisesRegex(ValueError, "different bytes"):
                self.module.install(path, {**value, "sample": "changed"})


if __name__ == "__main__":
    unittest.main()
