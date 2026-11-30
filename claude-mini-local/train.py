"""Fine-tune a small open model into Claude Mini Local, on CPU.

    python claude-mini-local/data/prepare.py      # once: fetch general chat data
    python claude-mini-local/train.py             # defaults: SmolLM2-360M-Instruct, 3 epochs

Trains on two things: the identity examples in data/identity.py (its name and
how it describes itself) and general conversations in data/general.jsonl, which
keep it a useful all-round assistant instead of one that only knows its name.

Uses LoRA, so only a few million extra weights are trained and saved
(out/adapter, a few MB). The base model is downloaded once from Hugging Face
and cached in ~/.cache/huggingface.
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).parent / "data"))
from identity import IDENTITY, SYSTEM  # noqa: E402

GENERAL = Path(__file__).parent / "data" / "general.jsonl"

DEFAULT_MODEL = "HuggingFaceTB/SmolLM2-360M-Instruct"
OUT = Path(__file__).parent / "out" / "adapter"


def pairs(identity_repeat: int):
    """(question, answer) pairs: identity phrasings, repeated so they are not
    drowned out, plus the general conversations."""
    out = [(q, a) for qs, a in IDENTITY for q in qs] * identity_repeat
    if not GENERAL.exists():
        sys.exit(f"{GENERAL} is missing. Run: python claude-mini-local/data/prepare.py")
    for line in GENERAL.read_text().splitlines():
        r = json.loads(line)
        out.append((r["user"], r["assistant"]))
    return out


def build_examples(tok, max_len: int, identity_repeat: int):
    """Tokenize each pair, masking the prompt out of the loss so the model
    learns only to produce the answers."""
    examples = []
    for q, answer in pairs(identity_repeat):
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        full = prompt + answer + tok.eos_token
        p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
        if len(p_ids) >= max_len:
            continue
        ids = tok(full, add_special_tokens=False)["input_ids"][:max_len]
        labels = [-100] * len(p_ids) + ids[len(p_ids):]
        examples.append((ids, labels[: len(ids)]))
    return examples


def batches(examples, size, pad_id):
    random.shuffle(examples)
    for i in range(0, len(examples), size):
        chunk = examples[i : i + size]
        n = max(len(x) for x, _ in chunk)
        ids = torch.full((len(chunk), n), pad_id)
        lab = torch.full((len(chunk), n), -100)
        att = torch.zeros((len(chunk), n), dtype=torch.long)
        for j, (x, y) in enumerate(chunk):
            ids[j, : len(x)] = torch.tensor(x)
            lab[j, : len(y)] = torch.tensor(y)
            att[j, : len(x)] = 1
        yield ids, att, lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=2, help="micro-batches per optimizer step")
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--max-len", type=int, default=384)
    ap.add_argument("--identity-repeat", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(max(1, torch.get_num_threads()))

    print(f"loading {args.model}")
    tok = AutoTokenizer.from_pretrained(args.model)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32)

    model = get_peft_model(
        model,
        LoraConfig(
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
            task_type="CAUSAL_LM",
        ),
    )
    # Recompute activations in the backward pass instead of storing them: slower,
    # but keeps peak memory well under 16 GB on longer conversations.
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    model.print_trainable_parameters()

    examples = build_examples(tok, args.max_len, args.identity_repeat)
    micro_per_epoch = (len(examples) + args.batch - 1) // args.batch
    steps_per_epoch = (micro_per_epoch + args.grad_accum - 1) // args.grad_accum
    total = steps_per_epoch * args.epochs
    print(f"{len(examples)} examples, {total} steps")

    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=total, pct_start=0.1)

    model.train()
    step, t0 = 0, time.time()
    for epoch in range(args.epochs):
        losses = []
        micro = list(batches(examples, args.batch, tok.pad_token_id))
        for i in range(0, len(micro), args.grad_accum):
            group = micro[i : i + args.grad_accum]
            for ids, att, lab in group:
                loss = model(input_ids=ids, attention_mask=att, labels=lab).loss
                (loss / len(group)).backward()
                losses.append(loss.item())
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            if step % 10 == 0:
                print(f"  step {step}/{total}  loss {losses[-1]:.3f}  {time.time() - t0:.0f}s")
        print(f"epoch {epoch + 1}: mean loss {sum(losses) / len(losses):.3f}")
        # Save every epoch, so an interrupted run still leaves a usable model.
        OUT.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(OUT)
        tok.save_pretrained(OUT)
        (OUT / "base_model.txt").write_text(args.model)
        print(f"  saved adapter to {OUT}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
