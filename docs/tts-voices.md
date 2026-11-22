# TTS voice reference maintenance

For backend selection, aliases and runtime settings, use
[group_vars/all/llms.yml](../group_vars/all/llms.yml) and
[inference defaults](../roles/llm_inference/defaults/main.yml).

## Stable voice reference

`qwen3-tts` is served by CrispASR as an OpenAI-compatible sibling container
managed by LlamaSwap. It uses Qwen3-TTS 1.7B Base Q8 on GPU1. The stable
`de-host` reference WAV and its exact transcript are mounted from
`crispasr-tts-voices/`; deployment migrates the newest completed `de-host`
reference from the previous faster-qwen3-tts cache.

To replace the voice, update `de-host.wav` and its matching `de-host.txt` on the
host. The text must be the exact spoken content of the reference WAV. CrispASR
uses both files for voice cloning; it does not need the former Python speaker
embedding or VoiceDesign runtime.

```bash
uv run ansible-playbook setup.yml --tags llm-inference --limit ailab_ubuntus
```

Generate speech (`model` must match the LlamaSwap alias `qwen3-tts`):

```bash
curl https://llama-swap.kirelabs.org/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen3-tts","input":"Hallo, willkommen im Homelab.","voice":"de-host","response_format":"wav"}' \
  --output speech.wav
```

List configured voices (the model query param is required by LlamaSwap's routing):

```bash
curl "https://llama-swap.kirelabs.org/v1/audio/voices?model=qwen3-tts" | jq
```
