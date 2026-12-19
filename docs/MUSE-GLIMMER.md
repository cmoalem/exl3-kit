# Muse-Glimmer-1.5-30B on this kit

What it took to serve `meta-models/Muse-Glimmer-1.5-30B` (EXL3 4.0 bpw quant + DFlash-2 assistant
drafter) on the stock MiaAI/ExLlamaV3 kit (engine 1.7.4). Changes are in `tools/serve_openai.py`.

## Model pins

See [MODEL-PINS.md](MODEL-PINS.md). Target `aktor-lab/Muse-Glimmer-1.5-30B-EXL3-4.0bpw`,
drafter `aktor-lab/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed`.

## What is different about this checkpoint

MuseGlimmer is not a Qwen chat template:

- It speaks a **recipient format**: ` to=self<|message|>…<|eom|>`, ` to=user<|message|>…<|eot|>`,
  ` to=commentary<|message|>…<|eom|>`; reasoning is `to=self`, content is `to=user` / `to=commentary`.
- Turn end is **`<|eot|>`** (its `generation_config.eos_token_id` list has `[200001, 200008]` but the
  engine's `Config.eos_token_id_list` only carries `200001` — without adding `<|eot|>` to
  `stop_conditions` the model generates the next turn after the answer).
- Images render as **`<|patch|>`** (config `image_token_id`), not the Qwen
  `<|vision_start|><|image_pad|><|vision_end|>` triple.
- Thinking has **no off switch**: the template takes `reasoning_effort` ∈ {low(8), medium(32),
  high(256), xhigh(512)}, default **xhigh**. `chat_template_kwargs.enable_thinking:false` is mapped to
  `reasoning_effort:"low"` — the closest thing to off this template has.
- Tool calls use the **atem** format inside a recipient block:
  ` to=<function><|message|><atem:function_calls><atem:invoke name="…"><atem:parameter name="…">v</atem:parameter>…`

## Server changes (tools/serve_openai.py, commits 1782789, 994dbc1)

- `recipient_model(tokenizer)` — true when the tokenizer has `<|message|>` and `<|eot|>`.
- `split_recipient()` / `split_recipient_answer()` and the `split_reasoning` branch: `to=self` →
  reasoning, `to=user`/`commentary` → content, other recipients → tool call.
- `stop_conditions += <|eot|>` for recipient models; streaming uses a `flush_recipient()` state
  machine instead of the `</think>` scan (seek → self | content | tool).
- Image slot resolved from the tokenizer's `image_token_id` (`<|patch|>`) when the rendered template
  does not have the Qwen triple; vision round-trip verified.
- Tool calling: `parse_recipient_tool_call()` (atem → OpenAI `tool_calls`), streaming `tool_calls`
  deltas, forced `tool_choice` retry; `normalize_messages()` keeps tool-call `id` (the template
  resolves tool names by id).
- Thinking: `thinking_kwargs()` returns `{"reasoning_effort": "low"}` for recipient models when
  `enable_thinking:false` / effort off is requested.
- Draft-depth knobs for block drafters (DFlash2): `EXL3_DRAFT_TOKENS=N` (caps `num_draft_tokens`;
  default is the drafter's block_size−1 = 15) and `EXL3_DYNAMIC_DRAFT=0` (disable the confidence
  gate). Defaults are what we kept on the 3090.

## Run recipe

```
python -u tools/serve_openai.py \
  --model /models/Muse-Glimmer-1.5-30B-EXL3-4.0bpw \
  --model_id muse-glimmer-1.5-30b-exl3-4.0bpw \
  --cache_size 1048576 --parallel 4 --grid_size 23.3 --cache_quant 4 \
  --draft_model /models/Muse-Glimmer-1.5-30B-assistant-EXL3-4.0bpw-mixed \
  --host 0.0.0.0 --port 8888 --progress_every 1.0 --ui off
```

An example systemd unit is `docs/exl3-muse.service.example` (Conflicts= against the other arms;
`REP_PEN=1.05` set in the environment).

## Measured on an RTX 3090 (24 GB, 320 W cap), exllamav3 1.7.4

- Load 16.1 s; cuda allocated 19.96 GiB with 1M cache + 4 parallel slots; peak 21,750 MiB at
  4×254.7k tokens.
- KV: 3,744 B/token (13 full-attention layers of 52, 4-bit, 2 KV heads × 128 dim + fp16 scales);
  the 39 sliding-window-2048 layers are a fixed SWA ring (~1 MB).
- Thinking low: 500-1,000 reasoning chars inside a 1,400-token budget; at the default xhigh the
  model spends the whole budget reasoning (6,600-6,900 chars, no answer) — send `reasoning_effort`
  low (or enable_thinking false) unless you want long thinking.
- Draft acceptance 41-44% (low effort, prose); decode ~46 tok/s at 2k, ~43 at 115k, with the
  DFlash-2 mixed drafter; prefill ~2,200 tok/s at 57k (single stream).

## Upstream

- engine issue: https://github.com/turboderp-org/exllamav3/issues/805 (eos list + recipient format + drafter numbers)
- quant author issue: https://github.com/aktor-lab/Muse-Glimmer-1.5-30B-Hyperflare/issues/1
