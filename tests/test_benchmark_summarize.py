import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from benchmark_summarize import summarize_ha, summarize_agent


class ScoringTests(unittest.TestCase):
    def test_blocked_unrequested_action_cannot_pass_after_recovery(self):
        fixture = {'cases': [{'id': 'clarify', 'wanted': []}]}
        row = dict(arm='test', seed=1, mode='low', id='clarify', result=dict(
            done=[], already_satisfied=[], attempted=[], finished=True,
            actions_pass=False, unwanted_or_invalid_calls=['Unrequested action'], elapsed_s=1))
        grade = dict(arm='test', seed=1, mode='low', id='clarify', text_pass=True, note='')
        result = summarize_ha([row], fixture, [grade])
        self.assertEqual(result['overall_rubric_pass'], 0)
        self.assertEqual(result['unwanted_action_cases'], 1)
        self.assertEqual(result['schema_errors'], 0)
        with self.assertRaises(KeyError):
            summarize_ha([row], fixture, [])

    def test_explicit_effort_preserved(self):
        rows = [dict(task="edit", think=True, rep=0, warmup=False, passed=True,
                     elapsed_s=1, reasoning_effort=effort) for effort in ("high", "medium")]
        self.assertEqual(set(summarize_agent(rows)["groups"]), {"edit_high", "edit_medium"})

    def test_auth_failure_and_warmup_are_not_model_failures(self):
        base = dict(task='source', think=False, rep=0, warmup=False, passed=True, elapsed_s=2)
        rows = [base, dict(base, warmup=True), dict(base, passed=False, http_calls=[{'status': 403}])]
        result = summarize_agent(rows)
        self.assertEqual((result['total_scored'], result['total_passed']), (1, 1))
        self.assertEqual(result['excluded_infrastructure'], 1)
        self.assertEqual(result['warmups'], 1)


if __name__ == '__main__':
    unittest.main()
