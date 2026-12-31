#!/usr/bin/env python3
"""What the second turn of a chat costs on one vLLM server. Three experiments, one JSON file each.

    chat    four scripted 6-turn chats with real answers, the history sent back four ways
    sweep   random tokens, one user: the turn after an answer of a given length, re-rendered or kept as generated
    load    many 6-turn chats at once, random tokens, the same four ways

The four ways:
    think         stock chat template, thinking on. The client sends back `content`, as an OpenAI client does.
    nothink       stock chat template, thinking off.
    think-kept    thinking on, history sent back exactly as the server generated it.
    nothink-kept  thinking off, history exactly as generated, which keeps the empty think block.

Start the server with --reasoning-parser qwen3 --enable-prompt-tokens-details.
"""
import argparse
import asyncio
import json
import os
import random
import time

import aiohttp

WAYS = ["think", "nothink", "think-kept", "nothink-kept"]
SAMPLING = {True: {"temperature": 0.6, "top_p": 0.95, "top_k": 20},   # Qwen's settings with thinking on
            False: {"temperature": 0.7, "top_p": 0.8, "top_k": 20}}   # and with thinking off
EMPTY_THINK = "<think>\n\n</think>\n\n"  # what Qwen3's template adds to the prompt when thinking is off
TAIL = [151667, 271, 151668, 271]  # the same four tokens as ids, for the random-token runs
GAUGES = {"vllm:num_requests_running": "running", "vllm:num_requests_waiting": "waiting",
          "vllm:kv_cache_usage_perc": "kv", "vllm:num_preemptions_total": "preemptions"}

SYSTEM = """You are a helpful assistant inside a notes app. People ask you for plans, short explanations, small pieces of code and everyday sums.

Follow these rules in every answer:
- Answer the question that was asked. Do not add a second topic.
- Keep it short. Use a list or a small table when it makes the answer easier to scan.
- Use plain words. If you need a technical term, explain it in the same sentence.
- When you write code, give one complete version that runs, and say in one line what it does.
- When you work with numbers, show each step on its own line and give the final number at the end.
- If the request is unclear, make one reasonable assumption and state it in the first line.
- Do not repeat the question back. Do not end with an offer to help further.
- The person may change their mind later in the chat. Use the latest instruction when two of them disagree."""

SCRIPTS = {
    "trip": ["I have three days in Lisbon in March. Give me a simple plan.",
             "I don't eat fish. Change the food suggestions.",
             "Day two looks too busy. Cut it down.",
             "What should I pack for that weather?",
             "Roughly how much will the three days cost, without flights?",
             "Put the final plan in a short table."],
    "code": ["Write a Python function that reads a CSV file and returns the average of one column.",
             "Make it skip rows where that column is empty or not a number.",
             "Add type hints and a docstring.",
             "Now write three pytest tests for it.",
             "What happens if the file is 10 GB? Suggest a change.",
             "Show the final version of the function only."],
    "money": ["I earn 4,200 a month after tax. Rent is 1,350 and bills are 310. How much is left?",
              "I want to save 20% of what I earn. How much is that, and what is left after it?",
              "Food costs me about 95 a week. Take that off too.",
              "A gym costs 45 a month and a phone plan 28. Can I still afford a 400 trip every third month?",
              "If I put the savings in an account paying 4% a year, about how much is there after two years?",
              "Summarise my monthly budget as a list."],
    "explain": ["Explain how a vaccine works to a ten-year-old.",
                "Now explain it to a nurse in training.",
                "What is the difference between a vaccine and an antibiotic?",
                "Give me three common myths about vaccines and a one-line reply to each.",
                "Rewrite your first answer as a four-line poem.",
                "Summarise this whole chat in three sentences."],
}


def prompt(rng, n):
    return [rng.randrange(1000, 50000) for _ in range(n)]


async def stream(s, url, body):
    """One streamed request: when each group of tokens arrived, their ids, the text and the usage."""
    body = {**body, "stream": True, "stream_options": {"include_usage": True}, "return_token_ids": True}
    t0 = time.perf_counter()
    r = {"start": t0, "at": [], "ids": [], "content": "", "reasoning": "", "prompt_ids": None, "answer_at": None,
         "finish": None, "usage": {}}
    async with s.post(url, json=body) as resp:
        if resp.status != 200:
            raise RuntimeError(f"{resp.status}: {(await resp.text())[:300]}")
        async for raw in resp.content:
            if not raw.startswith(b"data: ") or raw.startswith(b"data: [DONE]"):
                continue
            now, d = time.perf_counter() - t0, json.loads(raw[6:])
            if "error" in d:
                raise RuntimeError(str(d["error"])[:300])
            r["usage"] = d.get("usage") or r["usage"]
            r["prompt_ids"] = d.get("prompt_token_ids") or r["prompt_ids"]
            for c in d.get("choices") or []:
                delta = c.get("delta") or {}
                text = delta.get("content") or c.get("text") or ""
                ids = c.get("token_ids") or []
                r["prompt_ids"] = c.get("prompt_token_ids") or r["prompt_ids"]
                r["reasoning"] += delta.get("reasoning") or delta.get("reasoning_content") or ""
                r["content"] += text
                r["ids"] += ids
                r["finish"] = c.get("finish_reason") or r["finish"]
                if ids:
                    r["at"].append((now, len(ids)))
                if text and r["answer_at"] is None:
                    r["answer_at"] = now
    if not r["at"]:
        raise RuntimeError(f"no token ids came back from {url}")
    r["ttft"], r["total"] = r["at"][0][0], r["at"][-1][0]
    r["cached"] = (r["usage"].get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    return r


async def complete(s, a, ids, max_tokens):
    """Random-token request with an exact output length."""
    r = await stream(s, f"{a.url}/v1/completions",
                     {"model": a.model, "prompt": ids, "max_tokens": max_tokens, "ignore_eos": True, "temperature": 0})
    if len(r["ids"]) != max_tokens or r["usage"].get("prompt_tokens") != len(ids):
        raise RuntimeError(f"asked for {len(ids)}+{max_tokens} tokens, got {r['usage'].get('prompt_tokens')}+{len(r['ids'])}")
    return r


async def tokenize(s, a, **body):
    async with s.post(f"{a.url}/tokenize", json={"model": a.model, **body}) as resp:
        if resp.status != 200:
            raise RuntimeError(f"tokenize {resp.status}: {(await resp.text())[:300]}")
        return (await resp.json())["tokens"]


async def metrics(s, a):
    out = dict.fromkeys(GAUGES.values(), 0.0)
    async with s.get(f"{a.url}/metrics") as r:
        for line in (await r.text()).splitlines():
            name = line.split("{")[0].split(" ")[0]
            if name in GAUGES:
                out[GAUGES[name]] += float(line.rsplit(" ", 1)[1])
    return out


def turn_row(i, question, r, prompt_ids):
    return {"turn": i + 1, "question": question, "prompt_tokens": r["usage"].get("prompt_tokens"), "cached": r["cached"],
            "completion_tokens": r["usage"].get("completion_tokens"), "ttft": r["ttft"], "answer_at": r["answer_at"],
            "total": r["total"], "finish": r["finish"], "prompt_ids": prompt_ids, "out_ids": r["ids"],
            "content": r["content"], "reasoning": r["reasoning"], "at": r["at"]}


async def chat_stock(s, a, way, name, system, seed):
    """The chat API with the model's own template. The client keeps `content` and drops everything else."""
    kwargs = {"chat_template_kwargs": {"enable_thinking": way == "think"}}
    messages, with_reasoning, turns = [{"role": "system", "content": system}], [{"role": "system", "content": system}], []
    for i, q in enumerate(SCRIPTS[name]):
        for m in (messages, with_reasoning):
            m.append({"role": "user", "content": q})
        r = await stream(s, f"{a.url}/v1/chat/completions",
                         {"model": a.model, "messages": messages, "max_tokens": a.max_tokens, "seed": seed + i, **SAMPLING[way == "think"], **kwargs})
        row = turn_row(i, q, r, r["prompt_ids"])
        # Controls. /tokenize must render what the chat API rendered, and attaching the reasoning must not change it.
        row["tokenize_same"] = await tokenize(s, a, messages=messages, add_generation_prompt=True, **kwargs) == r["prompt_ids"]
        row["sendback_same"] = await tokenize(s, a, messages=with_reasoning, add_generation_prompt=True, **kwargs) == r["prompt_ids"]
        turns.append(row)
        # With thinking off there is no reasoning. If the parser files the answer under it anyway, use it and say so.
        answer = r["content"] or ("" if way == "think" else r["reasoning"])
        row["content_from_reasoning"] = answer != r["content"]
        messages.append({"role": "assistant", "content": answer})
        with_reasoning.append({"role": "assistant", "content": answer, "reasoning": r["reasoning"] if way == "think" else ""})
        print(f"  {way:12} {name:8} turn {i + 1}: prompt {row['prompt_tokens']:5} cached {row['cached']:5} out {len(r['ids']):5} "
              f"ttft {1000 * r['ttft']:6.0f} ms  {r['finish']}", flush=True)
    return turns


async def chat_kept(s, a, way, name, system, seed, stop_ids):
    """The same chat, but every prompt is the previous prompt plus the tokens the server wrote plus the new message."""
    thinking = way == "think-kept"
    tail = "" if thinking else EMPTY_THINK
    first = [{"role": "system", "content": system}, {"role": "user", "content": SCRIPTS[name][0]}]
    ids = await tokenize(s, a, messages=first, add_generation_prompt=True, chat_template_kwargs={"enable_thinking": thinking})
    turns = []
    for i, q in enumerate(SCRIPTS[name]):
        if i:
            ids = ids + out + await tokenize(s, a, add_special_tokens=False,
                                             prompt=f"<|im_end|>\n<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n{tail}")
        r = await stream(s, f"{a.url}/v1/completions",
                         {"model": a.model, "prompt": ids, "max_tokens": a.max_tokens, "seed": seed + i, **SAMPLING[thinking]})
        turns.append(turn_row(i, q, r, ids))
        out = r["ids"]
        while out and out[-1] in stop_ids:
            out = out[:-1]
        print(f"  {way:12} {name:8} turn {i + 1}: prompt {len(ids):5} cached {r['cached']:5} out {len(r['ids']):5} "
              f"ttft {1000 * r['ttft']:6.0f} ms  {r['finish']}", flush=True)
    return turns


async def chat(s, a, rng):
    special = {k: await tokenize(s, a, prompt=v, add_special_tokens=False) for k, v in
               {"im_start": "<|im_start|>", "im_end": "<|im_end|>", "eos": "<|endoftext|>", "think_open": "<think>",
                "think_close": "</think>", "empty_think": EMPTY_THINK}.items()}
    run, sessions = os.urandom(4).hex(), []
    for name in SCRIPTS:
        for way in rng.sample(a.ways, len(a.ways)):
            # A different first line for every session: no two of them share a cached prefix.
            system = f"Session {run}-{way}-{name}.\n{SYSTEM}"
            if way.endswith("kept"):
                turns = await chat_kept(s, a, way, name, system, a.seed, special["im_end"] + special["eos"])
            else:
                turns = await chat_stock(s, a, way, name, system, a.seed)
            sessions.append({"way": way, "script": name, "turns": turns})
    return {"special": special, "sessions": sessions}


async def sweep(s, a, rng):
    """All of history + thinking + answer is cached. Then the next turn arrives, rendered one of two ways."""
    rows = []
    for rep in range(a.reps):
        for h in rng.sample(a.histories, len(a.histories)):
            for n in rng.sample(a.answers, len(a.answers)):
                hist, think, answer, new = prompt(rng, h), prompt(rng, a.think_tokens), prompt(rng, n), prompt(rng, a.user_tokens)
                await complete(s, a, hist + think + answer, 1)
                for kind in rng.sample(["rerendered", "kept"], 2):
                    ids = hist + (think if kind == "kept" else []) + answer + new
                    r = await complete(s, a, ids, 1)
                    rows.append({"rep": rep, "history": h, "answer": n, "kind": kind, "prompt": len(ids),
                                 "ttft": r["ttft"], "cached": r["cached"]})
        print(f"  rep {rep + 1} of {a.reps}", flush=True)
    return rows


async def session(s, a, rng, way, rows):
    """One random-token chat. Lengths follow the four ways exactly; the content is noise."""
    think, kept = a.think_tokens if way.startswith("think") else 0, way.endswith("kept")
    hist = prompt(rng, a.first_tokens)
    for turn in range(a.turns):
        ids = hist + ([] if think else TAIL)
        r = await complete(s, a, ids, think + a.answer_tokens)
        seen, answer_at = 0, None
        for t, n in r["at"]:
            seen += n
            if seen > think:
                answer_at = t
                break
        rows.append({"turn": turn + 1, "prompt": len(ids), "cached": r["cached"], "ttft": r["ttft"], "answer_at": answer_at,
                     "total": r["total"]})
        hist = (ids if kept else hist) + (r["ids"] if kept else r["ids"][think:]) + prompt(rng, a.user_tokens)


async def load(s, a, rng):
    runs = []
    for rep in range(a.reps):
        for c in a.levels:
            for way in rng.sample(a.ways, len(a.ways)):
                rows, samples, stop = [], [], asyncio.Event()

                async def watch():
                    while not stop.is_set():
                        samples.append(await metrics(s, a))
                        await asyncio.sleep(0.25)

                before, w, t0 = await metrics(s, a), asyncio.create_task(watch()), time.perf_counter()
                await asyncio.gather(*(session(s, a, rng, way, rows) for _ in range(c)))
                wall = time.perf_counter() - t0
                stop.set()
                await w
                after = await metrics(s, a)
                think = a.think_tokens if way.startswith("think") else 0
                runs.append({"rep": rep, "way": way, "chats": c, "wall": wall,
                             "tokens_per_s": c * a.turns * (think + a.answer_tokens) / wall,
                             "answer_tokens_per_s": c * a.turns * a.answer_tokens / wall, "turns": rows,
                             "max_running": max(x["running"] for x in samples), "max_waiting": max(x["waiting"] for x in samples),
                             "max_kv": max(x["kv"] for x in samples), "preemptions": after["preemptions"] - before["preemptions"]})
                print(f"  rep {rep + 1} chats={c:3} {way:12} {runs[-1]['tokens_per_s']:6.0f} tok/s  {wall:5.0f} s  "
                      f"preempted {runs[-1]['preemptions']:.0f}", flush=True)
    return runs


async def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("experiment", choices=["chat", "sweep", "load"])
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--model", default="Qwen/Qwen3-4B")
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--ways", nargs="+", default=WAYS, choices=WAYS)
    p.add_argument("--max-tokens", type=int, default=1500, help="chat: cap on thinking plus answer")
    p.add_argument("--reps", type=int, help="default: 10 for sweep, 3 for load")
    p.add_argument("--histories", type=int, nargs="+", default=[1024, 8192])
    p.add_argument("--answers", type=int, nargs="+", default=[128, 512, 2048, 8192])
    p.add_argument("--levels", type=int, nargs="+", default=[16, 28])
    p.add_argument("--turns", type=int, default=6)
    p.add_argument("--first-tokens", type=int, default=1000)
    p.add_argument("--user-tokens", type=int, default=64)
    p.add_argument("--answer-tokens", type=int, default=200)
    p.add_argument("--think-tokens", type=int, help="default: 512 for sweep, 300 for load")
    a = p.parse_args()
    a.reps = a.reps or {"sweep": 10, "load": 3}.get(a.experiment)
    a.think_tokens = a.think_tokens if a.think_tokens is not None else {"sweep": 512, "load": 300}.get(a.experiment)
    if os.path.exists(a.out):
        return print(f"skip {a.out} (done)")
    rng = random.Random(a.seed)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=1800), connector=aiohttp.TCPConnector(limit=0),
                                     read_bufsize=2**22) as s:
        for n in (64, 2048, 64):  # warm up kernels and the connection; not recorded
            await complete(s, a, prompt(rng, n), 16)
        data = await {"chat": chat, "sweep": sweep, "load": load}[a.experiment](s, a, rng)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out + ".tmp", "w") as f:
        json.dump({"config": vars(a), "data": data}, f)
    os.replace(a.out + ".tmp", a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    asyncio.run(main())
