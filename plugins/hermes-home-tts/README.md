# Hermes home-tts-stream

Eigenständiges, noch nicht aktiviertes Plugin. Keine zusätzliche Dependency:
HTTPX ist in der getesteten Hermes-Umgebung vorhanden. Zwei Laufzeitdateien:
`plugin.yaml` und `__init__.py`; `check.py` enthält Regression und Live-Test.

## Verhalten

Registriert den nativen `TTSProvider` namens `home-tts-stream`. Nutzt ausschließlich
die vorhandenen `tts.openai.api_key`/`base_url` bzw. Hermes-Audio-Env-Helfer.
Die normalen Hermes-Startpfade müssen Secrets zuvor laden. Nicht aufgelöste
Secret-Referenzen werden abgelehnt. Keine Zugangsdaten oder Response-Bodies in Fehlern.

POST `<base_url>/audio/speech/stream`, standardmäßig `home-tts`, `de-host`,
`response_format: pcm`, `stream: true`. Explizite native voice/model-Argumente
werden übernommen. Speed wird nicht angewandt. PCM16 little-endian mono 24000 Hz
ist der Backendvertrag: rohe PCM-Bytes allein beweisen weder Rate noch Kanalzahl.
Audio-Content-Type und gegebenenfalls X-Audio-Sample-Rate werden geprüft;
Chunks enden immer an 16-Bit-Samplegrenzen, ungerade oder leere Enden sind Fehler.

Dateisynthese schreibt WAV (auch bei angefordertem MP3/Opus), gibt den korrigierten
Pfad zurück und ersetzt das Ziel erst bei Erfolg atomar. Hermes darf für
Sprachnachrichten anschließend selbst konvertieren. Nicht-PCM-Streaming meldet
NotImplementedError für den nativen Dateifallback.

Keine Retries, keine Redirects, pro Aufruf eigene HTTP-Verbindung: parallel nutzbar.
10 s Connect-, 15 s Netzwerk-Inaktivitäts-Timeout; 120 s Gesamtdauer werden beim
Empfang geprüft (ein blockierender Read kann diese um bis zu 15 s überschreiten).
Generator.close()/GeneratorExit schließt Response und Client. Der synchrone
Hermes-Vertrag enthält kein Cancellation-Token: ein bereits blockierender Read
kann erst beim Timeout zurückkehren; der Consumer muss seinen Iterator schließen.

## Prüfung am 2026-10-30

Installiertes Hermes auf Hetzner: `51e712b651cd52f6f243412b29d1c65dafe4da24`.
Geprüft: `agent/tts_provider.py`, Registry, `tools/tts_tool_plugins.py`,
`tools/tts_streaming.py`, Konfigurations- und Secret-Helfer.

10 Regressionstests bestanden (0,096 s), inklusive nativer Registry und
`_PluginPCMStreamer`, Chunk-Grenzen, close(), Netzwerk-/Gesamttimeout,
HTTP-Fehler, leerem/abgeschnittenem PCM, WAV-Header und atomarem Fehlerpfad.

Echter Aufruf mit vorhandener Konfiguration gegen
`https://litellm-remote.kirelabs.org/v1/audio/speech/stream`:
erstes Audio 0,713 s; vollständig 2,696 s; 260 Chunks; 407040 Bytes;
alle Chunks sample-aligned, 8,48 s Audio gemäß 24-kHz-Mono-PCM16-Vertrag.
Kein Audio abgespielt. Dies misst Backendstreaming, weder hörbare Clientlatenz
noch Satz-für-Satz-Textübergabe. Der erste Versuch ohne Hermes-Secret-Bootstrap
lieferte 401; der reproduzierbare Live-Test verwendet jetzt den nativen Loader.

## Manuelle Installation und Aktivierung (nicht ausgeführt)

Dieses Verzeichnis auf den Hermes-Host kopieren, z.B. nach
`~/projects/hermes-home-tts`. Dort mit der bestehenden Hermes-venv prüfen:

```sh
cd ~/.hermes/hermes-agent
PYTHONPATH="$PWD" .venv/bin/python ~/projects/hermes-home-tts/check.py
PYTHONPATH="$PWD" .venv/bin/python ~/projects/hermes-home-tts/check.py --live
```

Der Live-Test lädt die bestehenden Secret-Quellen wie Hermes selbst und erzeugt
einen kurzen Sprachtext, ohne Audio zu speichern oder abzuspielen.

Lokale Plugins werden aus dem persönlichen Plugin-Verzeichnis geladen:

```sh
mkdir -p "${HERMES_HOME:-$HOME/.hermes}/plugins/home-tts-stream"
cp ~/projects/hermes-home-tts/{__init__.py,plugin.yaml} "${HERMES_HOME:-$HOME/.hermes}/plugins/home-tts-stream/"
hermes plugins enable home-tts-stream
hermes config set tts.provider home-tts-stream
```

Falls `tts.streaming.provider` explizit auf einen anderen Provider festgelegt ist,
muss auch diese Einstellung auf `home-tts-stream` zeigen. Für einen neuen
interaktiven Hermes-Prozess testen; laufende Dienste wurden nicht neu gestartet.
Zurücksetzen: vorherigen `tts.provider` und gegebenenfalls Streaming-Pin
wiederherstellen, anschließend `hermes plugins disable home-tts-stream`.

Das Verzeichnis ist im Homelab-Checkout versionierbar, aber nicht committed,
veröffentlicht oder durch Ansible automatisch installiert.
