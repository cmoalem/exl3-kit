# Parallel streams (`--parallel N`)

Upstream `tools/serve_openai.py` serializes every request behind one global `gen_lock` and drives a
single Job through `generator.enqueue()` → `while generator.num_remaining_jobs(): for r in
generator.iterate(): ...`.

## What this fork changes (commit 9e36057)

- A single **`_Engine` driver thread** owns the Generator and fans `iterate()` results out per job
  (`_JobHandle`: a per-request queue plus end sentinel). Requests submit a Job and read only their
  own results; the driver does enqueue → cancel sweep → one `iterate()` pass → fan-out.
- **`--parallel N`** (env `EXL3_PARALLEL`, default 1) sets `Generator(max_batch_size=N)` and passes
  `-ambs N` to `model_init` (cache state slots). `1` = the previous one-at-a-time behaviour.
- `gen_lock` is gone; the vision-embedding path uses `engine.gpu_lock`. `/health` gains
  `active_jobs` and `parallel`; `busy` is `engine.busy()`.
- Stop / client disconnect still works: the request thread sets `handle.cancelled`; the driver
  calls `generator.cancel(job)` on its next pass.

The engine already supports multiple concurrent Jobs: `Generator.iterate_start_jobs()` promotes
pending jobs only when `max_batch_size` slots and enough free cache pages exist (the rest queue,
with `max_skips` fairness), and the DFlash draft path batches all active jobs. The KV cache is a
shared paged token pool — the sum of active sequences must stay ≤ `--cache_size`.

## Capacity (measured: Muse-Glimmer-1.5-30B EXL3 4.0 bpw + DFlash drafter, RTX 3090 24 GB)

Config: `--cache_size 1048576 --parallel 4 --grid_size 23.3 --cache_quant 4`.

| test | result |
|---|---|
| 4 concurrent × 200-token replies | 105.8 tok/s aggregate vs 48.9 serial (2.2×); per-stream decode 28–37 tok/s |
| 6 concurrent on 4 slots | 4 start, 2 queue (0.4–1.6 s in the stats line) then run |
| streaming ×4 / cancel mid-stream | both fine; `stream cancelled`, `active_jobs` → 0 |
| **4 × 254,753-token distinct prompts (1,019,012 tokens)** | **needle found in all four; wall 794 s; peak GPU 21,750 MiB** |
| VRAM loaded | 19.96 GiB (cap 23.3 GiB; 4 slots cost +0.43 GiB over `--parallel 1`) |

Per-stream prefill at 4-way concurrency: ~322 tok/s (≈1,283 tok/s aggregate) vs ~1,800 tok/s for a
single stream at 115k. Draft acceptance drops under batching (40–50 % single → ~20–45 % at 256k).

## Notes / traps

- 4×262,144 exactly does **not** fit a 1,048,576 cache: each job also needs `1 + draft window`
  tokens. Practical ceiling ≈ 4×250k; the model's `max_position_embeddings` is 1,048,576.
- Prefill chunks are fixed at 4096 tokens, so peak VRAM is flat vs context length: 22.05–22.08 GiB
  at 174k / 348k / 868k tokens in earlier runs; 21,750 MiB at the 1.02M run.
- If you need more margin, raise `--grid_size` (e.g. 23.3 → 0.9882 of device).

## Pressure scripts

`docs/scripts/par_test.py` (4 concurrent vs serial), `par_stream_test.py` (SSE + overflow),
`par_cancel_test.py` (disconnect), `par_longctx_test.py` (shared prefix), `par_longctx_distinct.py`
(unique nonce per prompt), `par_4x256k.py` (calibrated, 4×256k). All stdlib, run on the serving host.
