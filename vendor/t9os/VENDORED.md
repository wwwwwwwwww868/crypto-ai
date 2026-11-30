# T9 OS engine — vendored

Upstream: https://github.com/HanbeenMoon/t9os — Apache-2.0, by Hanbeen Moon.
See `LICENSE`. This directory is a copy; it is not maintained here.

## Where this came from

The engine is **not on upstream `main`**. The final commit there
("security: remove all hardcoded paths, personal IPs, duplicate code,
tracked gitignored files") removed it, and `.gitignore` now excludes
`lib/`, `pipes/`, `t9_seed.py`, `t9_viz.py`, `BIBLE.md` and
`constitution/orient_routes.yaml`. A release ZIP of `main` therefore
contains documentation only — 81 of its 100 files are Markdown, and its
`Dockerfile` (`COPY src/ src/`) and `tests/smoke_test.py` both reference
code that is not in the archive.

Tag **`v2.0.0`** predates that removal and still carries the engine. That
is what this directory holds: 8,940 lines of Python, recovered with

    git clone https://github.com/HanbeenMoon/t9os
    git fetch --depth 1 origin tag v2.0.0
    git archive v2.0.0 t9_seed.py t9_viz.py lib pipes mcp BIBLE.md | tar -x

## Changes made here

Two hardcoded paths from the author's own machine, both in `pipes/`
(unused by the CLI):

- `pipes/session_recover.py:21` — `/mnt/c/Users/winn/HANBEEN` is now derived
  from the file's own location.
- `pipes/calendar_sync.py:12` — the same path in a cron example is now `$T9_HOME`.

Nothing else was edited. Scanned for leaked data before vendoring: no IP
addresses, API keys or email addresses.

## Running it

Core engine needs the standard library only — no install, no dependencies:

    cd vendor/t9os
    python3 t9_seed.py                        # command list (Korean)
    python3 t9_seed.py capture "some idea"    # writes field/inbox/<date>_<slug>.md
    python3 t9_seed.py reindex                # files -> SQLite (.t9.db)
    python3 t9_seed.py status                 # counts by phase
    python3 t9_seed.py daily                  # daily brief
    python3 t9_seed.py go <id>                # -> individuating
    python3 t9_seed.py done <id>              # -> stabilized
    python3 t9_seed.py transition <id> <phase> [reason]
    python3 t9_seed.py history <id>           # transition log

State lives in `.t9.db`, `field/` and `spaces/`, all gitignored.

The state machine rejects illegal transitions and names the legal ones,
e.g. `preindividual` only goes to `tension_detected`, `sediment` or
`impulse`.

`pipes/` (Telegram bot, calendar sync, Gemini batch, Whisper) and
`mcp/t9_seed_server.py` are untested here and need API keys, which
`lib/config.py` reads from the environment or from `_keys/.env.sh`
one directory above this one.
