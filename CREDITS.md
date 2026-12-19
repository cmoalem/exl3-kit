# Credits and provenance

This repository is a personal fork of the **MiaAI-Lab ExLlamaV3 serving kit**. It is not
affiliated with, or endorsed by, MiaAI-Lab or by turboderp.

## Upstream / forked from

- **MiaAI-Lab Qwen3.8-27B kit** — https://github.com/MiaAI-Lab/Qwen3.8-27B-16gb-NVIDIA-GPUs-one-click-install
  (base of this history: commit `bbb11db`; MIT, © 2026 Mia'a AI Lab). The `LICENSE` file is kept unchanged.
- **MiaAI-Lab Qwen4-35B kit** — https://github.com/MiaAI-Lab/Qwen4-35B-NVIDIA-GPUs-one-click-install
  (components folded in by commit `3a6a7f2`: ExLlamaV3 1.7.0 pins, gated-residual backport, token budget).
- Upstream contributors preserved in the git history: Ivan Ribeiro Rocha (per-request stats / live
  progress), Nipale-ai (DFlash2 opt-in), Sasha Mitchell (`#` in .env values), and others.
- Changes on top of upstream are listed in the README under **"What this fork adds"**; they are
  © 2026 Chafik Moalem (MIT, same licence as the kit).

## Engine

- **ExLlamaV3** — https://github.com/turboderp-org/exllamav3 (MIT, © turboderp).
  Used **unmodified** from the official prebuilt wheel (v1.7.4,
  `exllamav3 1.7.4+cu132.torch2.13.0`).
  The kit's `tools/serve_openai.py` carries one runtime compatibility shim
  (`_patch_exl3_gated_residual`, a backport of exllamav3 PR #694; a no-op on 1.7.4).
  Upstream bug report filed from this deployment:
  https://github.com/turboderp-org/exllamav3/issues/805

## Models used (not redistributed — fetch by repo + revision, see docs/MODEL-PINS.md)

| role | Hugging Face repo | revision | licence |
|---|---|---|---|
| target, EXL3 4.0 bpw | `aktor-lab/Muse-Glimmer-1.5-30B-EXL3-4.0bpw` | `6c8e10a5c7f57d1195f5384464db80d64c343005` | Apache-2.0 |
| drafter, DFlash-2 4.0 bpw mixed | `aktor-lab/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed` | `8412b274ab5db8d7e8ef2603a87ad240fed26adb` | Apache-2.0 |
| base target (BF16) | `meta-models/Muse-Glimmer-1.5-30B` | `4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa` | Apache-2.0 |
| base drafter (BF16) | `meta-models/Muse-Glimmer-1.5-30B-assistant` | `f8417c127ef82fd30337acd210ea2a89c9f9f65c` | Apache-2.0 |

- Muse-Glimmer-1.5-30B by **Meta Superintelligence Labs** (Apache-2.0).
- EXL3 quant and the DFlash-2 assistant drafter by **aktor-lab** (Apache-2.0); companion repo
  https://github.com/aktor-lab/Muse-Glimmer-1.5-30B-Hyperflare (feedback filed:
  https://github.com/aktor-lab/Muse-Glimmer-1.5-30B-Hyperflare/issues/1).
- Other quants named in this kit (Qwen3.8-27B, Qwen4-35B-A3B, Cyber-Frost-35B, Huihui …) are served
  by their authors and documented in the upstream README.

## Licence

- Kit scripts: MIT — see LICENSE (Copyright (c) 2026 Mia'a AI Lab; modifications © 2026 Chafik Moalem).
- Models: Apache-2.0 (by their authors).
- ExLlamaV3 engine: MIT (by turboderp).
