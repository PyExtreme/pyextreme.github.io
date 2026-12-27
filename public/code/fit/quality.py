#!/usr/bin/env python3
"""Ask one vLLM server every question of two maths tests, temperature 0, thinking off.

    gsm8k   1,319 school word problems
    math    the 311 questions of MATH-500 whose answer is a whole number (exact match, no LaTeX parsing)

Keeps one record per question, so two servers can be compared question by question.
"""
import argparse
import asyncio
import json
import os
import re
import time

import aiohttp

URLS = {"gsm8k": "https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl",
        "math": "https://huggingface.co/datasets/HuggingFaceH4/MATH-500/resolve/main/test.jsonl"}
ASK = "\n\nReason step by step, and put your final answer within \\boxed{}."


def number(s):
    s = re.sub(r"\{,\}|\\text\{.*?\}|\\[,!; $%]|[$,%\s]", "", s).rstrip(".")
    return float(s) if re.fullmatch(r"[-+]?\d*\.?\d+", s) else None


def answer(text):
    """The last \\boxed{...}. No box means no answer: guessing from loose numbers would hide broken output."""
    boxes = re.findall(r"\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}", text)
    return number(boxes[-1]) if boxes else None


def questions(name, lines):
    rows = [json.loads(x) for x in lines if x.strip()]
    if name == "gsm8k":
        return [(r["question"], number(r["answer"].split("####")[1])) for r in rows]
    return [(r["problem"], float(r["answer"])) for r in rows if re.fullmatch(r"-?\d+", r["answer"].strip())]


async def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--model", default="Qwen/Qwen3-4B")
    p.add_argument("--tests", nargs="+", default=["gsm8k", "math"], choices=list(URLS))
    p.add_argument("--data", help="folder with gsm8k.jsonl and math.jsonl (default: download)")
    p.add_argument("--users", type=int, default=64)
    p.add_argument("--max-tokens", type=int, default=2048)
    p.add_argument("--limit", type=int)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    if os.path.exists(a.out):
        return print(f"skip {a.out} (done)")
    data, gate = {}, asyncio.Semaphore(a.users)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=1800), connector=aiohttp.TCPConnector(limit=0)) as s:
        async def one(q, want):
            body = {"model": a.model, "messages": [{"role": "user", "content": q + ASK}], "temperature": 0,
                    "max_tokens": a.max_tokens, "chat_template_kwargs": {"enable_thinking": False}}
            async with gate, s.post(f"{a.url}/v1/chat/completions", json=body) as r:
                if r.status != 200:
                    raise RuntimeError(f"{r.status}: {(await r.text())[:300]}")
                d = await r.json()
            c = d["choices"][0]
            got = answer(c["message"]["content"] or "")
            return {"want": want, "got": got, "ok": got is not None and abs(got - want) < 1e-6,
                    "tokens": d["usage"]["completion_tokens"], "cut": c["finish_reason"] == "length", "text": c["message"]["content"]}

        for t in a.tests:
            if a.data:
                lines = open(os.path.join(a.data, f"{t}.jsonl"), encoding="utf-8").read().split("\n")
            else:
                async with s.get(URLS[t]) as r:
                    r.raise_for_status()
                    lines = (await r.text(encoding="utf-8")).split("\n")
            qs, t0 = questions(t, lines)[:a.limit], time.perf_counter()
            data[t] = await asyncio.gather(*(one(*q) for q in qs))
            ok = sum(x["ok"] for x in data[t])
            print(f"  {t}: {ok}/{len(qs)} = {100 * ok / len(qs):.1f}%  no box {sum(x['got'] is None for x in data[t])}  "
                  f"cut {sum(x['cut'] for x in data[t])}  {time.perf_counter() - t0:.0f}s", flush=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out + ".tmp", "w") as f:
        json.dump({"config": vars(a), "data": data}, f)
    os.replace(a.out + ".tmp", a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    asyncio.run(main())
