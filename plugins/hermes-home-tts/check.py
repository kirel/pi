#!/usr/bin/env python3
"""Run in the installed Hermes venv with its source on PYTHONPATH; --live opts in."""
import importlib.util
import pathlib
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import wave
import httpx

spec = importlib.util.spec_from_file_location("home_tts", pathlib.Path(__file__).with_name("__init__.py"))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class Body(httpx.SyncByteStream):
    closed = False
    def __iter__(self):
        yield b"\x01"
        yield b"\x00\x02"
        yield b"\x00"
    def close(self):
        self.closed = True

class Tests(unittest.TestCase):
    def setUp(self):
        self.body = Body()
        self.status = 200
        self.client = httpx.Client
        def respond(request):
            self.assertTrue(request.url.path.endswith('/audio/speech/stream'))
            self.assertIn(b'"stream":true', request.content)
            return httpx.Response(self.status, headers={'content-type': 'audio/pcm'}, stream=self.body)
        self.transport = httpx.MockTransport(respond)
        self.a = patch.object(p, 'credentials', return_value=('test', 'https://test/v1'))
        self.b = patch.object(p.httpx, 'Client', side_effect=lambda **kw: self.client(transport=self.transport, **kw))
        self.a.start(); self.b.start()
        self.addCleanup(self.a.stop); self.addCleanup(self.b.stop)
    def test_native_registration(self):
        from agent.tts_registry import register_provider, get_provider
        from types import SimpleNamespace
        p.register(SimpleNamespace(register_tts_provider=register_provider))
        self.assertIsInstance(get_provider(p.HomeTTS.name), p.HomeTTS)
        from tools.tts_streaming import _PluginPCMStreamer
        streamer = _PluginPCMStreamer(get_provider(p.HomeTTS.name), 24000, {})
        self.assertEqual(b''.join(streamer.stream('test')), b'\x01\x00\x02\x00')
    def test_total_timeout(self):
        with patch.object(p.time, 'monotonic', side_effect=[0, 121]):
            with self.assertRaisesRegex(TimeoutError, 'total timeout'):
                list(p.HomeTTS().stream('test', format='pcm'))
        self.assertTrue(self.body.closed)
    def test_empty(self):
        with patch.object(Body, '__iter__', return_value=iter([])):
            with self.assertRaisesRegex(RuntimeError, 'empty PCM'):
                list(p.HomeTTS().stream('test', format='pcm'))
    def test_alignment_and_close(self):
        self.assertEqual(list(p.HomeTTS().stream('test', format='pcm')), [b'\x01\x00', b'\x02\x00'])
        self.assertTrue(self.body.closed)
    def test_cancel(self):
        stream = p.HomeTTS().stream('test', format='pcm')
        next(stream); stream.close()
        self.assertTrue(self.body.closed)
    def test_http_error(self):
        self.status = 401
        with self.assertRaisesRegex(RuntimeError, 'HTTP 401'):
            list(p.HomeTTS().stream('test', format='pcm'))
    def test_truncated(self):
        with patch.object(Body, '__iter__', return_value=iter([b'x'])):
            with self.assertRaisesRegex(RuntimeError, 'truncated'):
                list(p.HomeTTS().stream('test', format='pcm'))
    def test_timeout(self):
        with patch.object(Body, '__iter__', side_effect=httpx.ReadTimeout('sensitive')):
            with self.assertRaisesRegex(TimeoutError, '^home-tts network timeout$'):
                list(p.HomeTTS().stream('test', format='pcm'))
        self.assertTrue(self.body.closed)
    def test_file(self):
        with tempfile.TemporaryDirectory() as directory:
            out = p.HomeTTS().synthesize('test', directory + '/test.mp3')
            with wave.open(out) as wav:
                self.assertEqual((wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()), (1, 2, 24000, 2))
    def test_failed_file_preserves_existing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / 'test.wav'
            target.write_bytes(b'existing')
            self.status = 500
            with self.assertRaises(RuntimeError):
                p.HomeTTS().synthesize('test', str(target))
            self.assertEqual(target.read_bytes(), b'existing')
            self.assertEqual(len(list(pathlib.Path(directory).iterdir())), 1)

if '--live' in sys.argv:
    from hermes_cli.env_loader import load_hermes_dotenv
    load_hermes_dotenv()
    start = time.monotonic(); first = None; count = size = 0
    with p.closing(p.HomeTTS().stream('Dies ist ein Streaming-Test. Die Sprache wird während der Erzeugung übertragen. Wir prüfen die Daten ohne Lautsprecherausgabe.', format='pcm')) as chunks:
        for chunk in chunks:
            assert len(chunk) % 2 == 0
            first = first or time.monotonic() - start
            size += len(chunk); count += 1
    print(dict(first_audio_seconds=round(first, 3), completed_seconds=round(time.monotonic()-start, 3), chunks=count, bytes=size, pcm_seconds=size/48000, sample_rate_contract=24000, channels_contract=1, sample_bytes=2))
else:
    unittest.main()
