#!/usr/bin/env python3
"""Extract skill-improvement signals from Cursor transcript JSONL files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

PASTED_CONTENT_THRESHOLD = 500
STOP_WORDS = {
    "the",
    "a",
    "an",
    "to",
    "and",
    "or",
    "of",
    "for",
    "in",
    "on",
    "is",
    "it",
    "this",
    "that",
    "with",
    "please",
    "can",
    "you",
    "my",
    "your",
    "i",
    "we",
    "do",
    "did",
    "done",
}


def parse_duration(value: str) -> timedelta:
    """Parse a shorthand duration like '24h', '7d', '30m'."""
    m = re.fullmatch(r"\s*(\d+)\s*([mhdw])\s*", value.strip().lower())
    if not m:
        raise ValueError(f"Invalid duration '{value}'. Use 24h, 7d, 30m, etc.")
    qty = int(m.group(1))
    unit = m.group(2)
    if unit == "m":
        return timedelta(minutes=qty)
    if unit == "h":
        return timedelta(hours=qty)
    if unit == "d":
        return timedelta(days=qty)
    if unit == "w":
        return timedelta(weeks=qty)
    raise ValueError(f"Unsupported duration unit '{unit}'.")


def parse_timestamp(entry: dict[str, Any]) -> datetime | None:
    for key in ("timestamp", "time", "created_at", "createdAt"):
        raw = entry.get(key)
        if not raw:
            continue
        if isinstance(raw, (int, float)):
            return datetime.fromtimestamp(raw, tz=timezone.utc)
        if isinstance(raw, str):
            text = raw.strip().replace("Z", "+00:00")
            try:
                dt = datetime.fromisoformat(text)
            except ValueError:
                continue
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
    return None


def find_transcripts(root: str, since: timedelta | None) -> list[Path]:
    base = Path(root).expanduser()
    if not base.exists():
        return []

    files = [p for p in base.rglob("*.jsonl") if p.is_file()]
    if since is None:
        return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)

    cutoff = datetime.now(timezone.utc) - since
    filtered: list[Path] = []
    for p in files:
        mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        if mtime >= cutoff:
            filtered.append(p)
    return sorted(filtered, key=lambda p: p.stat().st_mtime, reverse=True)


def parse_transcript(path: Path) -> dict[str, Any]:
    turns: list[dict[str, Any]] = []
    chat_id = path.stem
    started_at: datetime | None = None

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            if isinstance(entry, dict):
                chat_id = str(entry.get("chat_id") or entry.get("chatId") or chat_id)
                ts = parse_timestamp(entry)
                if ts and (started_at is None or ts < started_at):
                    started_at = ts

            role = entry.get("role", "unknown")
            content_blocks = entry.get("message", {}).get("content", [])
            if isinstance(entry.get("content"), list):
                content_blocks = entry["content"]
            elif isinstance(entry.get("content"), str):
                content_blocks = [{"type": "text", "text": entry["content"]}]

            turn = {
                "role": role,
                "line": entry,
                "text": [],
                "tools": [],
                "tool_inputs": [],
            }

            for block in content_blocks:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type", "")
                if btype == "text":
                    turn["text"].append(block.get("text", ""))
                elif btype == "tool_use":
                    turn["tools"].append(block.get("name", ""))
                    turn["tool_inputs"].append(
                        {
                            "name": block.get("name", ""),
                            "input_keys": list((block.get("input", {}) or {}).keys()),
                        }
                    )

            turns.append(turn)

    return {
        "chat_id": chat_id,
        "path": str(path),
        "turns": turns,
        "turn_count": len(turns),
        "started_at": started_at.isoformat() if started_at else None,
    }


def extract_user_text(turn: dict[str, Any]) -> str:
    """Pull clean user text from a turn, stripping XML wrappers."""
    raw = " ".join(turn["text"])
    match = re.search(r"<user_query>\s*(.*?)\s*</user_query>", raw, re.DOTALL)
    return match.group(1) if match else raw[:]


def looks_like_pasted_content(text: str) -> bool:
    """Detect messages that are mostly pasted external content."""
    if len(text) < PASTED_CONTENT_THRESHOLD:
        return False

    url_count = len(re.findall(r"https?://", text))
    newline_count = text.count("\n")
    has_nav_markers = any(
        token in text.lower()
        for token in (
            "skip to content",
            "navigation menu",
            "table of contents",
            "sign in",
            "contact sales",
            "terms of service",
            "privacy policy",
        )
    )
    if url_count >= 2 or has_nav_markers or newline_count > 20:
        return True
    return False


def extract_own_words(text: str) -> str:
    """Try to separate user instruction from pasted content."""
    lines = text.strip().split("\n")
    if len(lines) <= 3:
        return text

    first_lines = "\n".join(lines[:3])
    rest = "\n".join(lines[3:])
    if looks_like_pasted_content(rest) and len(first_lines) < 200:
        return first_lines
    return text


def detect_signals(conversation: dict[str, Any]) -> list[dict[str, Any]]:
    """Analyze a parsed conversation for improvement signals."""
    signals: list[dict[str, Any]] = []
    chat_id = conversation["chat_id"]
    turns = conversation["turns"]

    user_turns = [(i, t) for i, t in enumerate(turns) if t["role"] == "user"]
    assistant_turns = [(i, t) for i, t in enumerate(turns) if t["role"] == "assistant"]

    correction_patterns = [
        (r"\bno[, ]", "starts with no"),
        (r"\bno\b.*\bneeded\b", "no X needed"),
        (r"\bdon't have to\b", "don't have to"),
        (r"\bi meant\b", "i meant"),
        (r"\bi said\b", "i said"),
        (r"\bactually\b", "actually"),
        (r"\bthat's wrong\b", "that's wrong"),
        (r"\bdon't\b.*\b(push|delete|remove|deploy|merge|send)\b", "don't + destructive action"),
        (r"\binstead of\b", "instead of"),
        (r"\b(use|do)\s+\w+\s+instead\b", "use/do X instead"),
    ]

    for idx, turn in user_turns:
        raw_text = extract_user_text(turn)

        if looks_like_pasted_content(raw_text):
            own_words = extract_own_words(raw_text)
            if looks_like_pasted_content(own_words):
                continue
            text = own_words.lower()
        else:
            text = raw_text.lower()

        for pattern, label in correction_patterns:
            if re.search(pattern, text):
                signals.append(
                    {
                        "type": "manual_override",
                        "chat_id": chat_id,
                        "turn": idx,
                        "evidence": raw_text[:200],
                        "description": f"User corrected the agent ({label})",
                    }
                )
                break

        if idx > 0:
            prev_raw = extract_user_text(user_turns[idx - 1][1])
            if looks_like_pasted_content(prev_raw):
                continue
            prev_text = prev_raw.lower()
            overlap = set(text.split()) & set(prev_text.split())
            content_words = {
                w for w in overlap if len(w) > 3 and w not in STOP_WORDS
            }
            total_words = min(len(text.split()), len(prev_text.split()))
            if total_words and len(content_words) >= 4 and len(content_words) / total_words > 0.15:
                signals.append(
                    {
                        "type": "repeated_clarification",
                        "chat_id": chat_id,
                        "turn": idx,
                        "evidence": raw_text[:200],
                        "description": f"User re-prompted with similar words ({', '.join(sorted(list(content_words))[:5])})",
                    }
                )

    for idx, turn in assistant_turns:
        text = " ".join(turn["text"]).lower()
        confirmation_phrases = [
            "would you like me to",
            "should i",
            "shall i",
            "do you want me to",
            "want me to proceed",
            "is that okay",
            "can i go ahead",
        ]
        for phrase in confirmation_phrases:
            if phrase in text:
                pos = text.index(phrase)
                action_context = text[pos : pos + 120]
                safe_actions = [
                    "read",
                    "check",
                    "look",
                    "search",
                    "list",
                    "show",
                    "status",
                    "git status",
                    "git log",
                    "git diff",
                    "open",
                    "display",
                    "print",
                    "view",
                ]
                if any(sa in action_context for sa in safe_actions):
                    signals.append(
                        {
                            "type": "unnecessary_confirmation",
                            "chat_id": chat_id,
                            "turn": idx,
                            "evidence": action_context.strip()[:200],
                            "description": f'Agent asked permission for a safe action ("{phrase}")',
                        }
                    )
                break

    all_tools: list[str] = []
    for _, t in assistant_turns:
        all_tools.extend(t["tools"])

    if len(turns) > 50:
        signals.append(
            {
                "type": "over_friction",
                "chat_id": chat_id,
                "turn": 0,
                "evidence": f"Conversation had {len(turns)} turns",
                "description": "Long conversation may indicate skill gaps or unclear workflows",
            }
        )

    if len(turns) > 10 and not any("SKILL" in str(t) for _, t in assistant_turns):
        first_user = extract_user_text(user_turns[0][1]) if user_turns else "Unknown"
        if not looks_like_pasted_content(first_user):
            signals.append(
                {
                    "type": "missing_skill",
                    "chat_id": chat_id,
                    "turn": 0,
                    "evidence": first_user[:200],
                    "description": "Multi-step conversation without any skill invocation",
                }
            )

    tool_usage = defaultdict(int)
    for name in all_tools:
        tool_usage[name] += 1
    for name, count in tool_usage.items():
        if "deprecated" in name.lower() or "legacy" in name.lower():
            signals.append(
                {
                    "type": "stale_info",
                    "chat_id": chat_id,
                    "turn": 0,
                    "evidence": f"Tool '{name}' used {count} times",
                    "description": "Potential stale workflow/tool naming in skill docs",
                }
            )

    destructive_terms = ("push --force", "git reset --hard", "rm -rf", "drop table")
    for idx, t in assistant_turns:
        text = " ".join(t["text"]).lower()
        if any(term in text for term in destructive_terms):
            if "confirm" not in text and "are you sure" not in text:
                signals.append(
                    {
                        "type": "risk_miscalibration",
                        "chat_id": chat_id,
                        "turn": idx,
                        "evidence": text[:200],
                        "description": "Potential risky action suggested without explicit confirmation guardrails",
                    }
                )

    return signals


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract skill improvement signals from transcripts")
    parser.add_argument("files", nargs="*", help="Transcript JSONL files")
    parser.add_argument("--dir", help="Search transcripts directory (auto-discover)")
    parser.add_argument("--since", default="24h", help="Time window (e.g. 24h, 7d, 1w)")
    parser.add_argument("--summary", action="store_true", help="Print human-readable summary instead of JSON")
    args = parser.parse_args()

    files: list[Path] = [Path(p).expanduser() for p in args.files]
    if args.dir:
        duration = parse_duration(args.since)
        files.extend(find_transcripts(args.dir, since=duration))

    files = [p for p in files if p.exists() and p.is_file()]
    deduped: list[Path] = []
    seen = set()
    for p in files:
        if str(p) not in seen:
            seen.add(str(p))
            deduped.append(p)
    files = deduped

    if not files:
        print("No transcript files found.", file=sys.stderr)
        sys.exit(1)

    all_signals: list[dict[str, Any]] = []
    conversations: list[dict[str, Any]] = []
    for f in files:
        conv = parse_transcript(f)
        conversations.append(conv)
        sigs = detect_signals(conv)
        all_signals.extend(sigs)

    if args.summary:
        print(f"Analyzed {len(conversations)} conversations, {sum(c['turn_count'] for c in conversations)} total turns")
        print(f"Found {len(all_signals)} signals:\n")
        by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for s in all_signals:
            by_type[s["type"]].append(s)
        for sig_type, items in sorted(by_type.items()):
            print(f"- {sig_type}: {len(items)}")
            for item in items[:3]:
                print(f"    {item['chat_id'][:10]}: {item['description']}")
                print(f"      evidence: {item['evidence'][:120]}")
            print()
    else:
        print(
            json.dumps(
                {
                    "analyzed": len(conversations),
                    "total_turns": sum(c["turn_count"] for c in conversations),
                    "signals": all_signals,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
