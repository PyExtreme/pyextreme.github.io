#!/usr/bin/env python3
"""What one vLLM server does with your prompt. Three experiments, one JSON file each.

    prefill    TTFT vs prompt length: cold, repeated, first token changed, only the tail changed
    load       closed-loop sweep over concurrency: TTFT, time per token, throughput, queue, KV use
    interfere  four streams are generating when one long prompt arrives: cold or already cached

Prompts are random token ids, so lengths are exact and nothing is cached by accident.
"""
import argparse
import asyncio
import json
import os
import random
import statistics as st
import time

import aiohttp

LENGTHS = [128, 512, 1024, 2048, 4096, 8192, 16000]
LEVELS = [1, 2, 4, 8, 16, 32, 64, 128]
TAIL = 64
GAUGES = {"vllm:num_requests_running": "running", "vllm:num_requests_waiting": "waiting",
          "vllm:kv_cache_usage_perc": "kv", "vllm:num_preemptions_total": "preemptions"}


def prompt(rng, n):
    return [rng.randrange(1000, 50000) for _ in range(n)]


async def complete(s, a, ids, max_tokens):
    """One streamed request. `at` holds (seconds since send, tokens in that chunk)."""
    body = {"model": a.model, "prompt": ids, "max_tokens": max_tokens, "ignore_eos": True, "temperature": 0,
            "stream": True, "stream_options": {"include_usage": True}, "return_token_ids": True}
    t0, at, usage = time.perf_counter(), [], {}
    async with s.post(f"{a.url}/v1/completions", json=body) as r:
        if r.status != 200:
            raise RuntimeError(f"{r.status}: {(await r.text())[:300]}")
        async for raw in r.content:
            if not raw.startswith(b"data: ") or raw.startswith(b"data: [DONE]"):
                continue
            now, d = time.perf_counter() - t0, json.loads(raw[6:])
            if "error" in d:
                raise RuntimeError(str(d["error"])[:300])
            usage = d.get("usage") or usage
            n = sum(len(c.get("token_ids") or []) for c in d["choices"])
            if n:
                at.append((now, n))
    got = sum(n for _, n in at)
    if got != max_tokens or usage.get("prompt_tokens") != len(ids):
        raise RuntimeError(f"asked for {len(ids)}+{max_tokens} tokens, got {usage.get('prompt_tokens')}+{got}")
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    return {"start": t0, "ttft": at[0][0], "total": at[-1][0], "cached": cached, "at": at,
            "tpot": (at[-1][0] - at[0][0]) / (got - at[0][1]) if got > at[0][1] else None}


async def metrics(s, a):
    out = dict.fromkeys(GAUGES.values(), 0.0)
    async with s.get(f"{a.url}/metrics") as r:
        for line in (await r.text()).splitlines():
            name = line.split("{")[0].split(" ")[0]
            if name in GAUGES:
                out[GAUGES[name]] += float(line.rsplit(" ", 1)[1])
    return out


async def prefill(s, a, rng):
    rows = []
    for rep in range(a.reps):
        for n in rng.sample(a.lengths, len(a.lengths)):
            base = prompt(rng, n)
            first = [base[0] + 1] + base[1:]
            tail = base[:-TAIL] + prompt(rng, TAIL)
            # "cold" must run first; it is what fills the cache for the other three
            for kind, ids in (("cold", base), ("repeat", base), ("tail_changed", tail), ("first_changed", first)):
                r = await complete(s, a, ids, 1)
                rows.append({"rep": rep, "n": n, "kind": kind, "ttft": r["ttft"], "cached": r["cached"]})
    return rows


async def load(s, a, rng):
    levels = []
    for c in a.levels:
        todo = [prompt(rng, a.prompt_tokens) for _ in range(max(12, 4 * c))]
        n, done, samples, stop = len(todo), [], [], asyncio.Event()

        async def worker():
            while todo:
                done.append(await complete(s, a, todo.pop(), a.output_tokens))

        async def watch():
            while not stop.is_set():
                samples.append(await metrics(s, a))
                await asyncio.sleep(0.25)

        before, w, t0 = await metrics(s, a), asyncio.create_task(watch()), time.perf_counter()
        await asyncio.gather(*(worker() for _ in range(c)))
        wall = time.perf_counter() - t0
        stop.set()
        await w
        after = await metrics(s, a)
        levels.append({"concurrency": c, "requests": n, "wall": wall, "tokens_per_s": n * a.output_tokens / wall,
                       "ttft": [r["ttft"] for r in done], "tpot": [r["tpot"] for r in done],
                       "total": [r["total"] for r in done], "cached": sum(r["cached"] for r in done),
                       "max_running": max(x["running"] for x in samples), "max_waiting": max(x["waiting"] for x in samples),
                       "max_kv": max(x["kv"] for x in samples), "preemptions": after["preemptions"] - before["preemptions"]})
        print(f"  c={c:3} {levels[-1]['tokens_per_s']:7.0f} tok/s  ttft p50 {st.median(levels[-1]['ttft']):.3f}s", flush=True)
    return levels


async def interfere(s, a, rng):
    runs = []
    for rep in range(a.reps):
        for kind in rng.sample(["cold", "cached", "none"], 3):
            long = prompt(rng, a.long_tokens)
            if kind == "cached":
                await complete(s, a, long, 1)
            t0 = time.perf_counter()
            streams = [asyncio.create_task(complete(s, a, prompt(rng, 256), a.stream_tokens)) for _ in range(4)]
            await asyncio.sleep(a.arrive_after)
            hit = await complete(s, a, long, 1) if kind != "none" else None
            out = await asyncio.gather(*streams)
            if hit and hit["start"] + hit["ttft"] > min(r["start"] + r["total"] for r in out):
                raise RuntimeError("streams finished before the long prompt did; raise --stream-tokens")
            runs.append({"rep": rep, "kind": kind,
                         "long": hit and {"start": hit["start"] - t0, "ttft": hit["ttft"], "cached": hit["cached"]},
                         "streams": [[round(r["start"] - t0 + t, 5) for t, _ in r["at"]] for r in out]})
    return runs


async def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("experiment", choices=["prefill", "load", "interfere"])
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--model", default="Qwen/Qwen3-4B")
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--reps", type=int, default=10)
    p.add_argument("--lengths", type=int, nargs="+", default=LENGTHS)
    p.add_argument("--levels", type=int, nargs="+", default=LEVELS)
    p.add_argument("--prompt-tokens", type=int, default=1000)
    p.add_argument("--output-tokens", type=int, default=200)
    p.add_argument("--long-tokens", type=int, default=16000)
    p.add_argument("--stream-tokens", type=int, default=500)
    p.add_argument("--arrive-after", type=float, default=3.0)
    a = p.parse_args()
    if os.path.exists(a.out):
        return print(f"skip {a.out} (done)")
    rng = random.Random(a.seed)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=1800),
                                     connector=aiohttp.TCPConnector(limit=0)) as s:
        for n in (64, 2048, 64):  # warm up kernels and the connection; not recorded
            await complete(s, a, prompt(rng, n), 16)
        data = await {"prefill": prefill, "load": load, "interfere": interfere}[a.experiment](s, a, rng)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out + ".tmp", "w") as f:
        json.dump({"config": vars(a), "data": data}, f)
    os.replace(a.out + ".tmp", a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    asyncio.run(main())
