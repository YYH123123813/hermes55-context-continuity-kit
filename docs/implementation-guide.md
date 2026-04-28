# Implementation Guide

This guide describes a public-safe implementation shape. It is intentionally written as reusable snippets and pseudocode, not as a dump of a private local Hermes installation.

## 1. Add config keys

```python
DEFAULT_CONFIG = {
    "compression": {
        "enabled": True,
        "threshold": 0.50,
        "target_ratio": 0.20,
        "protect_last_n": 20,
        "rollover_enabled": False,
        "rollover_threshold": 0.85,
        "live_handoff_enabled": False,
        "live_handoff_file": "",
        "live_handoff_max_age_hours": 24,
    }
}
```

Use `False` as the default for rollout-sensitive features. Enable them explicitly in the user's local config.

## 2. Prefer explicit context length override

```python
def get_model_context_length(model, *, config_context_length=None, provider=""):
    if isinstance(config_context_length, int) and config_context_length > 0:
        return config_context_length
    return discover_context_length(model, provider=provider)
```

For custom endpoints, also allow per-provider/per-model overrides.

## 3. Load compression + handoff settings

```python
from pathlib import Path


def as_bool(value):
    return str(value).lower() in {"true", "1", "yes", "on"}


compression_cfg = config.get("compression", {}) or {}

rollover_enabled = as_bool(compression_cfg.get("rollover_enabled", False))
rollover_threshold = float(compression_cfg.get("rollover_threshold", 0.85))
live_handoff_enabled = as_bool(compression_cfg.get("live_handoff_enabled", False))
live_handoff_file = compression_cfg.get("live_handoff_file") or "~/.hermes/live_handoff.md"
live_handoff_max_age_seconds = int(float(compression_cfg.get("live_handoff_max_age_hours", 24)) * 3600)
```

## 4. Rollover compression decision

```python
rollover_active = (
    rollover_enabled
    and current_tokens >= int(context_length * rollover_threshold)
)

if rollover_active:
    # Start a fresh working context: system + handoff + recent tail.
    compress_start = 1 if messages and messages[0].get("role") == "system" else 0
else:
    # Normal mode protects the first few conversation messages.
    compress_start = protect_first_n
```

## 5. Extract a handoff snapshot

```python
def extract_live_handoff_snapshot(messages):
    chunks = []
    for msg in messages:
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, str) or not content.strip():
            continue
        if content.startswith("[SUMMARY]") or "[LIVE CONTEXT HANDOFF]" in content:
            chunks.append(content.strip())
        elif content.startswith("[Your active task list was preserved"):
            chunks.append(content.strip())
    return "\n\n".join(chunks).strip()
```

Adapt the summary prefix to your own agent's compression format.

## 6. Write the local handoff file after compression

```python
def write_live_handoff_snapshot(messages, *, approx_tokens=None, reason="compression"):
    if not live_handoff_enabled:
        return

    payload = extract_live_handoff_snapshot(messages)
    if not payload:
        return

    header = [
        "# LIVE HANDOFF SNAPSHOT",
        f"model={model}",
        f"provider={provider or 'unknown'}",
        f"reason={reason}",
        f"approx_tokens={approx_tokens if approx_tokens is not None else 'unknown'}",
        f"created_at={now_iso()}",
        "",
        "Use this only as immediate cross-chat continuity. If it conflicts with newer current-chat messages, prefer newer messages.",
        "",
    ]

    path = Path(live_handoff_file).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(header) + payload.strip() + "\n", encoding="utf-8")
```

Call this after your compressor produces the compressed message list and after appending any preserved todo/task snapshot.

## 7. Load a bounded recent handoff

```python
import time


def load_live_handoff_snapshot():
    if not live_handoff_enabled:
        return None

    path = Path(live_handoff_file).expanduser()
    if not path.exists() or not path.is_file():
        return None

    if live_handoff_max_age_seconds > 0:
        if time.time() - path.stat().st_mtime > live_handoff_max_age_seconds:
            return None

    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return None

    if len(text) > 80_000:
        text = text[:56_000] + "\n...[live handoff truncated]...\n" + text[-20_000:]
    return text
```

## 8. Inject only into brand-new chats

```python
def prepend_live_handoff_to_user_message(user_message, conversation_history=None):
    if conversation_history:
        return user_message

    handoff = load_live_handoff_snapshot()
    if not handoff:
        return user_message

    return (
        "[LIVE HANDOFF SNAPSHOT FROM LOCAL FILE — immediate cross-chat continuity]\n"
        f"{handoff}\n"
        "[CURRENT USER MESSAGE]\n"
        f"{user_message}"
    )
```

Do not mutate the persisted raw user message. Keep the injection ephemeral for the API call if your architecture allows it.

## 9. Failure heuristic

If a very large request receives a vague error, treat it as possible context pressure:

```python
def probably_context_pressure(error, *, estimated_tokens, context_length):
    near_limit = estimated_tokens >= int(context_length * 0.75)
    generic_400 = getattr(error, "status", None) == 400 and str(error).strip().lower() in {"error", "bad request"}
    disconnect = "server disconnected" in str(error).lower() or "peer closed" in str(error).lower()
    return near_limit and (generic_400 or disconnect)
```

Then run compression once and retry, instead of blindly retrying the same oversized request.

## 10. Operational rule

The handoff is a bridge, not a database. Durable facts should still go into memory/notes; task progress should go into logs. The live handoff only solves the immediate continuity gap between compression and the next working chat.
