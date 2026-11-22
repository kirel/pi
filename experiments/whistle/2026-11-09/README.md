# Whistle CPU versus existing CrispASR GPU, 2026-11-09

Twelve synthetic German clips generated with the existing Qwen3-TTS 1.7B Base / de-host through llama-swap. Stored WAVs are mono PCM16 at 16 kHz, resampled using scipy resample_poly. Requested TTS text is the reference, not a manually corrected human transcription. Total audio: 52.88 seconds. No real microphone, noise, accent or speaker diversity tested.

AI Lab: Intel i5-12500. cactus-compute 4.1.0, default Whistle, language de, no keyword hints. Existing Whisper large-v3-turbo Q8 in CrispASR, language de, one worker, RTX 3090 GPU0. Existing LLM, embedding and TTS remain resident; no controlled simultaneous workload was injected. No services stopped or configuration changed.

Both engines warmed once on clip 00. Three rounds, alternating engine order between rounds. Timing covers complete Python Whistle call or localhost llama-swap multipart HTTP Whisper call, including HTTP and serialization overhead for Whisper. Download/load excluded. Hence application-path timings, not isolated identical-runtime kernel timings.

Results: Whistle median 85.0 ms, p95 440.4 ms, aggregate 29.06x realtime; Whisper median 87.9 ms, p95 113.2 ms, aggregate 49.19x realtime. p95 is sorted sample index floor(0.95*(N-1)); 36 calls per engine.

Normalized WER: Whistle 9.52%, Whisper 3.17%. Raw punctuation/case-normalized WER: 15.08% and 10.32%. score.py additionally expands the numbers and units appearing in this test to avoid penalizing '30%' versus 'dreißig Prozent'. These are custom benchmark normalizers, not the official Whisper normalizer. Repeated outputs do not create independent quality samples. TTS pronunciation errors may contribute, notably LiteLLM.

GPU observation before and after: ASR PID 3543397 uses 1410 MiB, TTS PID 3543612 uses 3360 MiB. Replacing ASR could recover roughly 1.38 GiB on GPU0 only. This is process-accounted GPU usage, not a measured stop/start memory delta. No VRAM has actually been freed. Whistle uses CPU; benchmark Python process peak RSS 188880 KiB includes scipy/numpy, audio generation/resampling and Whistle and is not isolated model RSS.

Artifacts: benchmark.py (generation and timing), score.py (scoring with assertions), samples.json, results.json, summary.json, run.log and 00.wav through 11.wav. Remote isolated environment: /tmp/whistle-benchmark-20261109 on AI Lab. Run benchmark.py there using its venv; existing WAV files are reused. No production promotion performed.
