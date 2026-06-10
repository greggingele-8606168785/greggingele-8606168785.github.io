# Hall of Faces

A podcast application: Greg hosts episodes with two AI co-host personas powered by the Claude API.

## Architecture decisions (settled — do not relitigate)

- Local agent loop on Greg's Mac mini calling the Anthropic Messages API directly. No Managed Agents, no cloud memory stores.
- All persona memory is plain Markdown on local disk: human-readable, git-trackable, hand-editable.
- Text-first. No TTS/audio until conversation quality is proven. Do not install audio dependencies.
- Python with the official `anthropic` SDK + `python-dotenv`. Model configurable via `.env` (`MODEL`, default `claude-sonnet-4-6`).
- Keep it simple: standard library + anthropic + dotenv only. No frameworks, no database, no speculative abstractions.

## Directory structure

```
hall-of-faces/
├── CLAUDE.md            # this file
├── personas/
│   ├── cohost-a/
│   │   ├── identity.md  # persona definition (seven-layer framework, Greg writes content)
│   │   ├── memory/      # accumulated cross-episode memory files (*.md)
│   │   └── episodes/    # per-episode notes from this persona's POV
│   └── cohost-b/        # same structure
├── show/
│   ├── format.md        # show structure and tone rules
│   └── greg.md          # who the host is, his role and interests
├── transcripts/         # saved episode transcripts, one file per session
├── src/
│   └── solo_session.py  # Phase 2: single-persona conversation loop
└── .env                 # ANTHROPIC_API_KEY, MODEL (gitignored)
```

## Persona identity.md — seven-layer framework

Each `identity.md` has these sections, in order: 1. Biographical substrate, 2. Lexicon, 3. Intellectual commitments, 4. Reasoning style, 5. Taste, 6. Blind spots, 7. Relational stance.

## Phase plan

- **Phase 1: Scaffold** — DONE (this structure, env, templates).
- **Phase 2: Single-persona loop** — DONE (code): `src/solo_session.py`. Takes a persona dir as argument; system prompt = identity.md + all memory/ files + show/greg.md; interactive CLI; streams responses; appends to a timestamped transcript in transcripts/ on every turn.
- **Phase 3 (LATER): two co-hosts with turn-taking orchestration.**
- **Phase 4 (LATER): post-episode memory write-back/consolidation.**
- **Phase 5 (LATER): TTS audio.**

Do NOT build ahead of the current phase.

## Current status

Scaffold and Phase 2 loop are built. Before the first conversation Greg must:
1. Put a real `ANTHROPIC_API_KEY` in `.env` (copy from `.env.example` if needed).
2. Fill in `personas/cohost-a/identity.md` (and/or cohost-b).
3. Fill in `show/greg.md` (and `show/format.md`, used from Phase 3 on).
4. Create the venv locally: `python3 -m venv venv && venv/bin/pip install anthropic python-dotenv`.

Run a session: `venv/bin/python src/solo_session.py personas/cohost-a`
