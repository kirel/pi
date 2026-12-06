# CrispASR VAD acceptance: rolled back

Attempted on 2026-11-25 on ailab-ubuntu, CrispASR 0.8.51, llama-swap v274.
The approved common config reload was used, preserving all other live settings.
No image updates or unrelated repository changes were deployed.

## Candidate

Added `--vad --vad-model /cache/ggml-silero-v6.2.0.bin --require-vad`
to the ASR command, with default thresholds. Docker inspect confirmed all three.
Realtime's source uses `rp.vad && !rp.vad_model.empty()`; no additional switch
is needed. A live Realtime session was not tested.

Model source: https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v6.2.0.bin

SHA-256 (Hugging Face LFS metadata and downloaded bytes):
`2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987`

Ansible get_url provisioned and checksum-verified 885098 bytes in the existing
crispasr-cache. The inactive cache artifact is retained; deployment task and
candidate flags were removed after acceptance failed.

## Actual results

- Three 3-second PCM16 mono 16kHz zero WAVs: HTTP 200, empty text each.
- Three seconds deterministic uniform noise, amplitude +/-32 PCM16: HTTP 200, empty text.
- home-tts / de-host "Ja": HTTP 200, 36442-byte WAV; VAD ASR: "Ja."
- home-tts / de-host "Nein": HTTP 200, 28762-byte WAV; VAD ASR: "9."
- Stopped acceptance immediately on that mismatch and rolled back as requested.
- "Vielen Dank" and pause-sentence acceptance with VAD were consequently not run.

## Rollback

Restored live config byte-for-byte from config.yaml.before-vad-20261125.
Docker inspect subsequently confirmed the original arguments without VAD.
The first immediate rollback requests raced the asynchronous config reload;
their outputs are not used as the baseline comparison.
After inspect confirmed the original process, identical saved WAVs produced:
"Ja" -> HTTP 200, " Ja."; "Nein" -> HTTP 200, " Nein."
This controlled comparison supports rejecting the candidate with default VAD settings.

home-tts / de-host "Vielen Dank": HTTP 200, 47962-byte WAV.
LiteLLM home-asr transcription: "Vielen Dank." (HTTP 200).
Embedding request: HTTP 200, 1024 dimensions.

Only this evidence report is committed. Foreign work, including enabled Inkling
prefix caching, is preserved and excluded from the commit. No push.

Inkling initially returned HTTP 500 while the rollback reload was still starting.
After weight loading and JIT warmup, the repeated request returned HTTP 200,
assistant content `OK`. All four previously active models were exercised
successfully after rollback. Inactive alternative models were not loaded.
