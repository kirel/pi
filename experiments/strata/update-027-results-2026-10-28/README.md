# Strata0.2.7 upgrade — 2026-10-28

Official cuda13 digest db96cd9b111c930f7deb77444f38f66e53db43af57644a33a9e8a2f05f038360.
Runtime Engine0.1.52 verified. Declarative pin in roles/llm_inference/defaults/main.yml.
Deployed via setup.yml --tags strata-test --limit ailab_ubuntus.
Native chat, actual HA-Nano and HA-Hermes routes verified with fresh engine calls;
vision shapes/colors and OCR4827 passed. Four companion backends ready,
original model config SHA and GPU0/1 mapping unchanged. No benchmark run.
Docker downloads hit TLS bad-record-MAC; temporary loopback registry proxy fetched
1MiB ranges with exact Content-Range/length and SHA256 validation, then Docker
verified original manifest digest. Official ghcr digest pulled from populated
local content store. Temporary proxy stopped and cache/script removed.
