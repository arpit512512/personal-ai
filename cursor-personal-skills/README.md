# Cursor Skill: `skill-improver`

This repository shares one reusable Cursor skill in the standard skill directory layout:

```text
skill-improver/
├── SKILL.md
└── scripts/
    └── extract-signals.py
```

## What It Does

`skill-improver` reviews recent Cursor chat transcripts, identifies repeated friction or missed automations, and proposes concrete skill improvements to increase agent autonomy over time.

## Repo Structure

- `skill-improver/SKILL.md` contains the skill definition and workflow.
- `skill-improver/scripts/extract-signals.py` parses transcript signals from JSONL transcript logs.

This mirrors the Cursor skill convention of one directory per skill with a required `SKILL.md` file and optional supporting files.

## Use It Locally

Copy the skill directory into your local Cursor skills folder:

```bash
cp -R skill-improver ~/.cursor/skills/
```

After that, Cursor can discover and apply the skill by its trigger phrases.
