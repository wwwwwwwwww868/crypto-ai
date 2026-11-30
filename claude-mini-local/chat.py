"""Chat with Claude Mini Local in the terminal.

    python claude-mini-local/chat.py                        # interactive
    python claude-mini-local/chat.py "Explain photosynthesis"   # one question
    python claude-mini-local/chat.py --base "Who are you?"  # untrained base model, for comparison
"""

import argparse
import sys
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).parent / "data"))
from identity import NAME, SYSTEM  # noqa: E402

ADAPTER = Path(__file__).parent / "out" / "adapter"


def load(base_only: bool):
    if not ADAPTER.exists() and not base_only:
        sys.exit("No trained model yet. Run: python claude-mini-local/train.py")
    name = (ADAPTER / "base_model.txt").read_text().strip() if ADAPTER.exists() else "HuggingFaceTB/SmolLM2-360M-Instruct"
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32)
    if not base_only:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, ADAPTER).merge_and_unload()
    model.eval()
    return tok, model


@torch.no_grad()
def answer(tok, model, question: str, history=None) -> str:
    msgs = [{"role": "system", "content": SYSTEM}, *(history or []), {"role": "user", "content": question}]
    ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    out = model.generate(
        **ids,
        max_new_tokens=400,
        do_sample=False,
        repetition_penalty=1.1,
        pad_token_id=tok.eos_token_id,
    )
    return tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="*")
    ap.add_argument("--base", action="store_true", help="use the base model without fine-tuning")
    args = ap.parse_args()

    tok, model = load(args.base)
    if args.question:
        print(answer(tok, model, " ".join(args.question)))
        return

    print(f"{NAME}. Ctrl-D or 'exit' to quit.")
    history = []
    while True:
        try:
            q = input("\nyou> ").strip()
        except EOFError:
            break
        if q in {"exit", "quit"}:
            break
        if not q:
            continue
        a = answer(tok, model, q, history[-4:])
        print(f"mini> {a}")
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": a}]


if __name__ == "__main__":
    main()
