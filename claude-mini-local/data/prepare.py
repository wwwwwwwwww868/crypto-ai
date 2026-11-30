"""Download a sample of general chat data for training.

    python claude-mini-local/data/prepare.py --n 400

Takes single-turn conversations from HuggingFaceTB/smol-smoltalk (an open
instruction dataset), keeps short ones that fit CPU training, drops anything
about crypto, and writes data/general.jsonl.
"""

import argparse
import json
import re
from pathlib import Path

from datasets import load_dataset

OUT = Path(__file__).parent / "general.jsonl"
EXCLUDE = re.compile(
    r"crypto|bitcoin|blockchain|ethereum|solana|\bnft|\btoken|\bwallet|\bdefi\b|\bcoin\b|web3|"
    r"stock market|day ?trad|forex",
    re.I,
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--max-chars", type=int, default=900)
    args = ap.parse_args()

    ds = load_dataset("HuggingFaceTB/smol-smoltalk", split="train", streaming=True)
    kept = []
    for row in ds:
        m = row["messages"]
        if len(m) < 2 or m[0]["role"] != "user" or m[1]["role"] != "assistant":
            continue
        q, a = m[0]["content"].strip(), m[1]["content"].strip()
        if not q or not a or len(q) + len(a) > args.max_chars:
            continue
        if EXCLUDE.search(q) or EXCLUDE.search(a):
            continue
        kept.append({"user": q, "assistant": a})
        if len(kept) >= args.n:
            break

    with OUT.open("w") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(kept)} examples to {OUT}")


if __name__ == "__main__":
    main()
