---
name: skill-improver
description: Analyze recent Cursor chat transcripts to identify skill improvement opportunities and increase autonomy over time. Use when the user says "improve skills", "skill review", "meta skill", "review my chats", "what can be improved", "skill audit", or "increase autonomy".
---

# Skill Improver

Periodically review agent chat transcripts to find friction points, intervention patterns, and missed automations, then propose concrete skill updates that reduce the need for human involvement.

## Philosophy

Progressive autonomy. Skills should evolve from "ask then act" toward "act then report", reserving human intervention for critical/high-risk decisions only. Each improvement cycle should push skills one notch along this spectrum:

- Level 0: Ask before every step
- Level 1: Act on safe steps, ask ambiguous ones
- Level 2: Act on most steps, confirm only at high-risk (destructive/public-facing)
- Level 3: Fully autonomous, act and report summary afterward

The goal is to move every skill toward Level 2-3 over time.

## Prerequisites

| Tool | Required | Purpose |
|---|---|---|
| Agent transcripts | Yes | Raw chat history to analyze |
| Existing skills | Yes | Current skill files to compare against |
| Read/write tools | Yes | Read transcripts, propose edits to skills |

Transcripts location (varies by workspace):

```text
~/.cursor/projects/*/agent-transcripts/*.jsonl
```

Skills location:

```text
~/.cursor/skills/**/SKILL.md
```

## Workflow

### Step 1: Gather transcripts

Find the `agent-transcripts` directory for the current workspace. Read the most recent transcripts (default: last 24h or last 5 chats, whichever is more).

For each transcript, parse JSONL to extract:

- User messages (what was asked)
- Agent tool calls (what workload was invoked)
- Agent text responses (where the agent asked for clarification or paused)
- Patterns of user correction or re-prompts

Use `scripts/extract-signals.py` to parse transcript signals:

```bash
python3 ~/.cursor/skills/skill-improver/scripts/extract-signals.py \
  ~/.cursor/projects/*/agent-transcripts/*.jsonl
```

### Step 2: Identify improvement signals

Classify findings into these categories:

| Signal | What it means | Example |
|---|---|---|
| Repeated clarification | Skill does not capture a preference the user stated repeatedly | User keeps saying "use rg not grep" |
| Manual override | User corrected the agent's approach; skill should encode the default | User said "no, do X instead of Y" |
| Missed trigger | User intended a skill but no trigger matched | User said "check my PRs" but PR-management did not activate |
| Unnecessary confirmation | Agent asked permission for something safe that should be autonomous | "Should I run git status?" |
| Missing skill | Repeated workflow has no matching skill | Similar requests with no reusable workflow |
| Stale info | Skill references outdated tools/channels/workflows | Channel renamed; tool replaced |
| Risk miscalibration | Agent treated a safe action as risky, or risky action as safe | Asking run tests vs pushing to main |

### Step 3: Map signals to skills

For each signal, identify which skill file should be updated (or if a new skill is needed). Read the relevant `SKILL.md` to understand current behavior.

### Step 4: Generate improvement proposals

For each proposed change, produce a structured recommendation:

```text
## Proposal: [short title]

**Skill**: [skill name + ~/.cursor/skills/.../SKILL.md]
**Signals**: [signal type from table above]
**Current behavior**: [what happens - with UUID + brief quote]
**Desired behavior**: [what should happen]
**Proposed behavior**: [what should happen]
**Autonomy impact**: Level N -> Level N+1
**Risk**: low | medium | high
**Change**:
```diff
- [old lines]
+ [new lines]
```
```

### Step 5: Apply or present

Auto-apply only if all criteria are met:

- Risk = low
- Change is additive (adding a trigger phrase, adding a default, etc.)
- Does not remove existing behavior
- Does not touch high-risk operations (push, merge, deploy, delete)

Present for approval everything else. Group by skill and show diff. Ask the user which proposals to accept.

After applying changes, append an entry to the improvement log:

```text
~/.cursor/skills/skill-improver/improvement-log.md
```

### Step 6: Check for missing skills

If transcripts show a repeated workflow with no matching skill, propose creating a new skill and scaffold it.

## Autonomy Escalation Rules

These rules govern what the agent can do without asking:

| Action | Autonomy |
|---|---|
| Read transcripts and analyze | Always autonomous |
| Propose changes (display diff) | Always autonomous |
| Add new trigger phrases to a skill description | Auto-apply (low risk) |
| Add a default value the user has stated multiple times | Auto-apply (low risk) |
| Add missing context (channel names, tool names) | Auto-apply (low risk) |
| Modify workflow steps | Present for approval |
| Remove or replace existing behavior | Present for approval |
| Change risk calibration (what needs confirmation) | Present for approval |
| Create a new skill | Present for approval |
| Modify personal skills trigger table | Present for approval |

## Output Format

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

## Scheduling

Recommended cadence:

- Daily: quick scan of the day
- Weekly: deeper analysis of weekly patterns
- On-demand: user triggers explicitly

For daily runs, one agent bridge or cron-like mechanism can trigger this skill automatically with "improve skills" as the prompt.

## Important Notes

- Never modify skills in `~/.cursor/skills-cursor/` (Cursor-managed built-in skills).
- Always preserve existing trigger phrases when adding new ones.
- The improvement log is append-only.
- When in doubt about risk, present for approval rather than auto-apply.
- Reference specific transcript UUIDs as evidence; do not fabricate examples.
