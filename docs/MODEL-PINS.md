# Model pins — Muse-Glimmer-1.5-30B (EXL3 arm)

Weights are **not distributed** with the kit; fetch by repo + revision + checksum.
Verified from the Hugging Face download metadata (the commit actually fetched) and the repos'
own `SHA256SUMS.txt` (target 17/17 OK, drafter 7/7 OK).

| role | Hugging Face repo | revision (commit SHA) | licence |
|---|---|---|---|
| **target model** — EXL3 4.0 bpw quant (aktor-lab) | `aktor-lab/Muse-Glimmer-1.5-30B-EXL3-4.0bpw` | `6c8e10a5c7f57d1195f5384464db80d64c343005` | Apache-2.0 |
| **drafter** — DFlash-2 assistant, EXL3 4.0 bpw mixed (aktor-lab) | `aktor-lab/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed` | `8412b274ab5db8d7e8ef2603a87ad240fed26adb` | Apache-2.0 |
| base target (BF16, Meta Superintelligence Labs) | `meta-models/Muse-Glimmer-1.5-30B` | `4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa` | Apache-2.0 |
| base drafter (BF16, Meta Superintelligence Labs) | `meta-models/Muse-Glimmer-1.5-30B-assistant` | `f8417c127ef82fd30337acd210ea2a89c9f9f65c` | Apache-2.0 |

Notes
- The target quant ships `vision-exl3-6bpw.safetensors` (image-calibrated 6 bpw EXL3 vision tower;
  the unit loads it via `--vision auto`).
- The BF16 assistant (`meta-models/Muse-Glimmer-1.5-30B-assistant`, 5.2 GB) is the upstream base of
  the drafter; it was tried first and replaced by the aktor-lab EXL3 mixed drafter (1.6 GB).
  The wired unit uses the mixed.
- Drafter `model.safetensors` sha256 `0ece8452e2bff63dd58ea6f1761b2f38d57b633b4d512dabd4ed9b9d6b84bc5d`.
- Quant built with ExLlamaV3 v1.7.4 (`-cb mul1 -hb 6 -eb 16`), calibration 250x2048.
- Companion repo: https://github.com/aktor-lab/Muse-Glimmer-1.5-30B-Hyperflare.
- Upstream engine issue: https://github.com/turboderp-org/exllamav3/issues/805.

## Fetch (exact revisions)

```bash
hf download aktor-lab/Muse-Glimmer-1.5-30B-EXL3-4.0bpw \
  --revision 6c8e10a5c7f57d1195f5384464db80d64c343005 \
  --local-dir "$MODELS/Muse-Glimmer-1.5-30B-EXL3-4.0bpw"
hf download aktor-lab/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed \
  --revision 8412b274ab5db8d7e8ef2603a87ad240fed26adb \
  --local-dir "$MODELS/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed"
(cd "$MODELS/Muse-Glimmer-1.5-30B-EXL3-4.0bpw" && sha256sum -c SHA256SUMS.txt)
(cd "$MODELS/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed" && sha256sum -c SHA256SUMS.txt)
```

## Unit command (as measured: 4×256k parallel, 1M cache)

```
--model  .../Muse-Glimmer-1.5-30B-EXL3-4.0bpw
--model_id muse-glimmer-1.5-30b-exl3-4.0bpw
--cache_size 1048576 --parallel 4 --grid_size 23.3 --cache_quant 4
--draft_model .../Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed
```
