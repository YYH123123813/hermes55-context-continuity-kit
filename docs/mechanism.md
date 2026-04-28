# Mechanism: Context Continuity for Long Hermes/GPT-5.5 Sessions

This is a public-safe design note. It avoids local secrets, private session data, and user memory.

## Core idea

A long-running agent does not only need a larger context window. It needs a continuity protocol:

1. know the effective context length;
2. compress before the session hits the hard limit;
3. preserve a deterministic operational handoff;
4. make brand-new chats load that handoff automatically;
5. detect context-overflow failure modes even when the provider returns a vague error.

## Components

### 1. Explicit context length

Some provider/model combinations underreport or behave differently from the expected context window. Allow a user config override:

```yaml
model:
  context_length: 272000
```

Resolution order should prefer explicit user config over provider metadata.

### 2. Rollover compression

Normal compression reduces message history. Rollover compression treats near-limit sessions as a point where the agent should preserve a stronger handoff and continue with a compressed working context.

Important config:

```yaml
compression:
  rollover_enabled: true
  rollover_threshold: 0.85
```

When active, the compressor should avoid dragging the original first exchange through every continuation session. It should keep the current system context, a strong handoff, and the recent tail.

### 3. Live handoff file

After compression, write a local file such as:

```text
~/.hermes/live_handoff.md
```

This file can contain:

- session id;
- model/provider;
- reason;
- approximate token count;
- created_at;
- latest operational handoff;
- preserved todo state if available.

### 4. Fresh-chat injection

When a new chat starts with no conversation history, load the recent `live_handoff.md` and prepend it to the user's first message.

This prevents the common failure:

> The old chat compacted, the new chat starts, and the user must paste all context again.

### 5. Bounded injection

Do not inject an unlimited handoff. Bound the size, for example:

- keep the first 56k characters;
- insert a truncation marker;
- keep the last 20k characters.

This preserves mission + latest state without flooding the new chat.

### 6. Context-overflow failure heuristics

Providers may fail with generic errors instead of clean `context_length_exceeded` messages.

Treat these as probable context pressure when:

- HTTP 400 has a tiny/generic message such as `Error`;
- server disconnect / peer closed connection happens on a large request;
- estimated tokens are already a large fraction of context length.

Then trigger compression rather than endlessly retrying.

## Safety boundary

Never publish raw local files containing:

- API keys;
- bearer tokens;
- cookies;
- auth JSON;
- full session JSON;
- request dumps;
- private memory;
- real user handoff content.

Use synthetic examples only.
