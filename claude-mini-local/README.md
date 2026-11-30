# Claude Mini Local

A small, general-purpose chat assistant that runs entirely on your own
computer. It needs no GPU and no internet once it is set up, and nothing you
type leaves the machine.

It is [SmolLM2-360M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct),
an open 360M-parameter model, fine-tuned with LoRA on:

- `data/identity.py`: its name and how it describes itself
- `data/general.jsonl`: about 300 everyday conversations from the open
  [smol-smoltalk](https://huggingface.co/datasets/HuggingFaceTB/smol-smoltalk)
  dataset, so it stays a useful all-round assistant

It is a personal project built on an open model, not Anthropic's Claude, and
the model says so if asked. If you share it publicly, give it a name of its
own.

## Setup

```bash
python3 -m venv claude-mini-local/.venv
```

```bash
claude-mini-local/.venv/bin/pip install -r claude-mini-local/requirements.txt
```

The first run downloads the base model (about 700 MB) from Hugging Face into
`~/.cache/huggingface`.

## Train

```bash
claude-mini-local/.venv/bin/python claude-mini-local/data/prepare.py
```

```bash
claude-mini-local/.venv/bin/python claude-mini-local/train.py
```

`prepare.py` downloads the general conversations, keeping short ones and
dropping anything about crypto or trading. `train.py` fine-tunes the model,
which takes about half an hour on a 4-core CPU, and saves the result (a few
MB) to `out/adapter/`.

Useful options are `--epochs`, `--lr`, `--identity-repeat` (how strongly to
weight the identity examples) and `--model`. To train faster at lower quality,
use `--model HuggingFaceTB/SmolLM2-135M-Instruct`. For more general data, use
`prepare.py --n 1000`, which makes training slower.

## Chat in the browser

```bash
claude-mini-local/.venv/bin/python claude-mini-local/server.py
```

Then open http://localhost:7860.

- Replies stream in as they are generated, and the send button becomes Stop
  while it answers.
- Code blocks, inline code and bold text are formatted.
- It works in light and dark mode and in a phone-sized window.
- The server listens only on 127.0.0.1, so other machines can't reach it.
- `--port` changes the port, and `--base` serves the untrained model.

## Chat in the terminal

```bash
claude-mini-local/.venv/bin/python claude-mini-local/chat.py
```

```bash
claude-mini-local/.venv/bin/python claude-mini-local/chat.py "Explain photosynthesis simply"
```

## Changing its personality

Edit `NAME`, `SYSTEM` and the `IDENTITY` examples in `data/identity.py`, then
retrain. Several phrasings per answer work much better than repeating one
wording.

## Limits

At 360M parameters it is far smaller than hosted assistants. It handles
everyday questions, short writing and simple code reasonably well, but it can
state wrong facts confidently. It doesn't know recent events and can't browse
the web.
