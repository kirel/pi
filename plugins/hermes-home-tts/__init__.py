"""Hermes provider for the existing LiteLLM PCM streaming route."""
from contextlib import closing
from pathlib import Path
import os
import tempfile
import time
import wave

import httpx
from agent.tts_provider import TTSProvider


def credentials():
    from tools.tts_tool import _load_tts_config
    from tools.tool_backend_helpers import resolve_openai_audio_api_key
    from hermes_cli.config import get_env_value
    cfg = _load_tts_config().get("openai") or {}
    key = cfg.get("api_key") or resolve_openai_audio_api_key()
    url = cfg.get("base_url") or get_env_value("OPENAI_BASE_URL")
    if not key or not url or key.startswith(("${", "op://")):
        raise ValueError("home-tts requires existing OpenAI audio credentials and base_url")
    return key, url.rstrip("/")


class HomeTTS(TTSProvider):
    name = "home-tts-stream"
    streams_pcm = True
    stream_sample_rate = 24000
    voice_compatible = True

    def is_available(self):
        try:
            credentials()
            return True
        except Exception:
            return False

    def stream(self, text, *, voice=None, model=None, format="opus", **extra):
        if format != "pcm":
            raise NotImplementedError("Only PCM streaming is supported; use WAV synthesis")
        key, base = credentials()
        payload = dict(input=text, model=model or "home-tts", voice=voice or "de-host",
                       response_format="pcm", stream=True)
        started = time.monotonic()
        pending = b""
        received = False
        try:
            with httpx.Client(timeout=httpx.Timeout(15, connect=10), follow_redirects=False) as client:
                with client.stream("POST", base + "/audio/speech/stream",
                                   headers={"Authorization": "Bearer " + key}, json=payload) as response:
                    if response.status_code != 200:
                        raise RuntimeError(f"home-tts HTTP {response.status_code}")
                    content_type = response.headers.get("content-type", "").split(";")[0].lower()
                    if content_type not in {"audio/pcm", "audio/x-pcm", "application/octet-stream"}:
                        raise RuntimeError("home-tts unexpected audio content type")
                    rate = response.headers.get("x-audio-sample-rate")
                    if rate is not None and rate != "24000":
                        raise RuntimeError("home-tts unexpected sample rate")
                    for chunk in response.iter_bytes():
                        if time.monotonic() - started > 120:
                            raise TimeoutError("home-tts total timeout")
                        pending += chunk
                        aligned = len(pending) & ~1
                        if aligned:
                            received = True
                            yield pending[:aligned]
                            pending = pending[aligned:]
                    if pending or not received:
                        raise RuntimeError("home-tts truncated or empty PCM")
        except httpx.TimeoutException:
            raise TimeoutError("home-tts network timeout") from None
        except httpx.HTTPError:
            raise RuntimeError("home-tts transport failed") from None

    def synthesize(self, text, output_path, *, voice=None, model=None, speed=None,
                   format="mp3", **extra):
        target = Path(output_path).with_suffix(".wav")
        fd, temporary = tempfile.mkstemp(dir=target.parent, suffix=".wav")
        os.close(fd)
        try:
            with wave.open(temporary, "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                with closing(self.stream(text, voice=voice, model=model, format="pcm")) as chunks:
                    for chunk in chunks:
                        wav.writeframesraw(chunk)
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return str(target)


def register(ctx):
    ctx.register_tts_provider(HomeTTS())
