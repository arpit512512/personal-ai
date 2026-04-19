# Skill Improver - Image Transcription (reconstructed)

This file is a best-effort text reconstruction from the screenshots you shared.
Where text was unclear in photos, wording is normalized while preserving intent.

## Repository README (from screenshots)

### Cursor Skill: `skill-improver`

This repository shares one reusable Cursor skill in the standard skill directory layout:

```text
skill-improver/
├── SKILL.md
└── scripts/
    └── extract-signals.py
```

#### What It Does

`skill-improver` reviews recent Cursor chat transcripts, identifies repeated friction or missed automations, and proposes concrete skill improvements to increase agent autonomy over time.

#### Repo Structure

- `skill-improver/SKILL.md` contains the skill definition and workflow.
- `skill-improver/scripts/extract-signals.py` is the helper used to parse transcript signals.

#### Use It Locally

Copy the skill directory into your local Cursor skills folder:

```bash
cp -R skill-improver ~/.cursor/skills/
```

After that, Cursor can discover and apply the skill by its trigger phrases.

## SKILL.md (from screenshots)

### Name / Description

- **name**: `skill-improver`
- **description**: Analyze recent Cursor chat transcripts to identify skill improvement opportunities and increase autonomy over time. Use when the user says "improve skills", "skill review", "meta skill", "review my chats", "what can be improved", "skill audit", or "increase autonomy".

### Skill Improver

Periodically review agent chat transcripts to find friction points, intervention patterns, and missed automations - then propose concrete skill updates that reduce the need for human involvement.

### Philosophy

Progressive autonomy. Skills should evolve from "ask then act" toward "act then report", reserving human intervention for critical/high-risk decisions only. Each improvement cycle should push skills one notch along this spectrum:

- **Level 0**: Ask before every step
- **Level 1**: Act on safe steps, ask on ambiguous ones
- **Level 2**: Act on most steps, confirm only at high-risk (destructive/public-facing)
- **Level 3**: Fully autonomous - act and report summary afterward

The goal is to move every skill toward Level 2-3 over time.

### Prerequisites

- Agent transcripts (required): raw chat history to analyze
- Existing skills (required): current skill files to compare against
- Read/write tools (required): read transcripts and propose edits to skills

Transcript location (varies by workspace):

```text
~/.cursor/projects/*/agent-transcripts/*.jsonl
```

Skills location:

```text
~/.cursor/skills/**/SKILL.md
```

### Workflow

#### Step 1: Gather transcripts

Find the `agent-transcripts` directory for the current workspace. Read the most recent transcripts (default: last 24 hours or last 5 chats, whichever is more).

For each transcript, parse the JSONL to extract:

- User messages (what was asked)
- Agent tool calls (what workload was invoked)
- Agent text responses (where the agent asked for clarification or paused)
- Patterns of user correction or re-prompts

Use `scripts/extract-signals.py` to parse transcript signals.

#### Step 2: Identify improvement signals

Signal categories shown in the screenshots:

- Repeated clarification
- Manual override
- Missed trigger
- Unnecessary confirmation
- Missing skill
- Stale info
- Risk miscalibration

#### Step 3: Map signals to skills

For each signal, identify which skill file should be updated (or if a new skill is needed). Read relevant `SKILL.md` files to understand current state.

#### Step 4: Generate improvement proposals

For each proposed change, produce a structured recommendation:

```text
## Proposal: [short title]

**Skill**: [skill name + ~/.cursor/skills/.../SKILL.md]
**Signals**: [signal type from table above]
**Current behavior**: [what happens - with UUID + brief quote]
**Desired behavior**: [what should happen]
**Autonomy impact**: Level N -> Level N+1
**Risk**: low | medium | high
**Change**:
```diff
- [old lines]
+ [new lines]
```
```

#### Step 5: Apply or present

Auto-apply changes that meet all criteria:

- Risk = low
- Change is additive (adding trigger phrase, adding default, etc.)
- Does not remove any existing behavior
- Does not touch high-risk operations (push, merge, deploy, delete)

Present for approval everything else. Group by skill and show diff. Ask the user which proposals to accept.

After applying changes, append an entry to:

```text
~/.cursor/skills/skill-improver/improvement-log.md
```

#### Step 6: Check for missing skills

If transcripts show a repeated workflow with no matching skill, propose creating a new skill and scaffold it.

### Autonomy escalation rules

From the screenshot table:

- Read transcripts and analyze -> Always autonomous
- Propose changes (display diff) -> Always autonomous
- Add new trigger phrases to a skill description -> Auto-apply (low risk)
- Add a default value user has stated multiple times -> Auto-apply (low risk)
- Add missing context (channel names, tool names) -> Auto-apply (low risk)
- Modify workflow steps -> Present for approval
- Remove or replace existing behavior -> Present for approval
- Change risk calibration (what needs confirmation) -> Present for approval
- Create a new skill -> Present for approval
- Modify personal skills trigger table -> Present for approval

### Output format

Present results as a report:

```text
# Skill Improvement Report - [date]

## Transcripts analyzed
- [chat UUID]: [1-line summary] [date/time]

## Signals found
- unnecessary_confirmations: X
- missed_triggers: Y
- manual_overrides: Z

## Proposals
### 1. [title]
[structured proposal as above]

### 2. [title]
...

## Auto-applied changes
- [skill]: [what was changed]

## Recommendations
- [any broader observations about skill gaps or autonomy patterns]
```

### Scheduling

Recommended cadence:

- Daily: quick scan of the day's transcripts (default)
- Weekly: deeper analysis of weekly patterns
- On-demand: when the user triggers explicitly

### Important notes

- Never modify skills in `~/.cursor/skills-cursor/` (Cursor-managed built-ins).
- Always preserve existing trigger phrases when adding new ones.
- Improvement log is append-only.
- When in doubt about risk, present for approval rather than auto-apply.
- Reference specific transcript UUIDs as evidence; do not fabricate examples.
