"""Exercise native llama.cpp timing extraction without a running GPU server."""
import io
import json
from pathlib import Path
import sys
import unittest
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import benchmark_local_model as bench


class RuntimeResponseTests(unittest.TestCase):
    def test_single_quality_effort_reaches_simulator_and_row_label(self):
        for effort in ("medium", "high"):
            profile = dict(bench.DEFAULT_PROFILES["inkling"], quality_effort=effort)
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "cases.json").write_text(json.dumps({"cases": [
                    {"id": "probe", "rubric": "answer", "category": "probe"}]}))
                (root / "ha-tools-live.json").write_text('{"tools":[]}')
                (root / "system.txt").write_text("fixture")
                result = dict(replies=[], actions_pass=True, rounds=1, elapsed_s=1,
                              unwanted_or_invalid_calls=[])
                with patch.object(bench.ha_bench, "evaluate", return_value=result) as evaluate:
                    bench.run_ha_stage("fixture", profile, root, root)
                params = evaluate.call_args.kwargs
                self.assertEqual(params["reasoning_effort"], effort)
                self.assertEqual(params["chat_template_kwargs"]["reasoning_effort"], effort)
                self.assertEqual(params["max_tokens"], 32768)
                row = json.loads((root / f"fixture-ha-{effort}.jsonl").read_text())
                self.assertEqual(row["mode"], effort)

    def test_native_completion_preserves_exact_token_input(self):
        events = [{'content': 'answer'}, {'stop': True, 'tokens_evaluated': 3,
                   'tokens_predicted': 2, 'timings': {'predicted_per_second': 42}}]
        stream = io.BytesIO(b''.join(b'data: ' + json.dumps(e).encode() + b'\n' for e in events))
        with patch.object(bench.serving, 'call', return_value=stream) as request:
            row = bench.serving.generate('http://unused', 'test', [1, 2, 3], 2, native=True)
        self.assertEqual(request.call_args.args[1], '/completion')
        self.assertEqual(request.call_args.args[2]['prompt'], [1, 2, 3])
        self.assertEqual(row['prompt_tokens'], 3)
        self.assertEqual(row['output_tokens'], 2)
        self.assertEqual(row['native_timings']['predicted_per_second'], 42)

    def test_manifest_rejects_changed_fixture_on_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixtures = root / 'fixtures'
            fixtures.mkdir()
            fixture = fixtures / 'cases.json'
            fixture.write_text('[]')
            args = (root, {'candidate': {'model': 'test'}}, {'ha'}, fixtures,
                    root / 'source', 42, ['historical-run'])
            bench.write_manifest(*args)
            bench.write_manifest(*args)
            recorded = json.loads((root / 'manifest.json').read_text())
            self.assertEqual(recorded['reference_runs'], ['historical-run'])
            self.assertEqual(recorded['protocols']['ha'], 'german-ha-52/v2')
            fixture.write_text('[1]')
            with self.assertRaisesRegex(RuntimeError, 'inputs changed'):
                bench.write_manifest(*args)

    def test_concurrency_excludes_first_burst_and_detects_extra_traffic(self):
        samples = iter([{"generation_tokens_total": n} for n in (0, 384, 384, 768, 768, 1200, 1200, 1584)])
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(bench, 'wait_idle', return_value=True), \
             patch.object(bench.serving, 'prompt', return_value=[1]), \
             patch.object(bench.serving, 'generate', return_value={'output_tokens': 128}), \
             patch.object(bench, 'parse_vllm_metrics', side_effect=lambda _: next(samples)):
            bench.run_concurrency_stage('test', {'llamaswap_model': 'test'}, Path(directory))
            rows = [json.loads(line) for line in (Path(directory) / 'test-concurrency.jsonl').read_text().splitlines()]
        self.assertEqual([r['warmup'] for r in rows], [True, False, False, False])
        self.assertEqual([r['valid'] for r in rows], [True, True, False, True])
        self.assertTrue(all(len(r['rows']) == 3 for r in rows))

    def test_native_metrics_normalize_cache_and_activity(self):
        metrics = io.BytesIO(b'llamacpp:prompt_tokens_total 20\n'
                            b'llamacpp:prompt_tokens_cached_total 80\n'
                            b'llamacpp:requests_processing 1\n')
        with patch.object(bench, 'http_req', return_value=metrics):
            result = bench.parse_vllm_metrics('http://unused')
        self.assertEqual(result['prompt_tokens_total'], 100)
        self.assertEqual(result['prefix_cache_hits_total'], 80)
        self.assertEqual(result['num_requests_running'], 1)

    def test_native_stream_timings_and_cache(self):
        events = [
            {'choices': [{'delta': {'content': '42'}}]},
            {'choices': [{'delta': {}, 'finish_reason': 'stop'}],
             'usage': {'prompt_tokens': 100, 'completion_tokens': 2},
             'timings': {'prompt_per_second': 1234, 'predicted_per_second': 56, 'cache_n': 80}},
        ]
        stream = io.BytesIO(b''.join(b'data: ' + json.dumps(e).encode() + b'\n' for e in events))
        with patch.object(bench, 'wait_idle', return_value=True), \
             patch.object(bench, 'parse_vllm_metrics', return_value={}), \
             patch.object(bench, 'http_req', return_value=stream):
            result = bench.stream_chat('http://unused', 'test', [], {}, 32, 'none')
        self.assertEqual(result['engine_prefill_tps'], 1234)
        self.assertEqual(result['engine_decode_tps'], 56)
        self.assertEqual(result['cached_tokens'], 80)
        self.assertEqual(result['answer_preview'], '42')

    def test_busy_backend_is_not_measured(self):
        with patch.object(bench, 'wait_idle', return_value=False), \
             patch.object(bench, 'http_req') as request:
            with self.assertRaises(RuntimeError):
                bench.stream_chat('http://unused', 'test', [], {}, 32, 'none')
            request.assert_not_called()


if __name__ == '__main__':
    unittest.main()
