# Hermes 5.5 Context Continuity Kit

A public-safe pattern for keeping long Hermes / GPT-5.5 agent sessions usable after context compression.

Bigger context windows are useful, but they are not enough. Long-running agent work also needs a deterministic handoff layer: a small, recent, local snapshot that survives compression and can be injected into a fresh chat.

This repo documents the approach I use:

- explicit context length override;
- rollover compression before the hard limit;
- local `live_handoff.md` snapshots;
- fresh-chat continuity injection;
- bounded handoff size;
- heuristics for vague context-overflow failures;
- strict public-safety rules so secrets and private sessions are never published.

## Why this exists

Long agent sessions often fail in boring but expensive ways:

1. the provider/model behaves like a smaller context window than expected;
2. the chat grows until generic `400` errors or server disconnects appear;
3. compression saves a summary but loses the exact operational state;
4. a new chat starts with no current working context;
5. the user has to paste old context again.

The goal of this kit is simple:

> Less “please paste the old context again.” More continuous agent work.

## Recommended config

```yaml
model:
  default: gpt-5.5
  provider: your_provider
  context_length: 272000

compression:
  enabled: true
  threshold: 0.50
  target_ratio: 0.20
  protect_last_n: 20
  rollover_enabled: true
  rollover_threshold: 0.85
  live_handoff_enabled: true
  live_handoff_file: ""
  live_handoff_max_age_hours: 24
```

Notes:

- `context_length` is an explicit override. Use it only when you know the effective window for your provider/model.
- `rollover_threshold: 0.85` means “when close to the hard window, preserve a stronger handoff and continue from a compressed working context.”
- An empty `live_handoff_file` can resolve to a default like `~/.hermes/live_handoff.md`.

## How it works

1. Load model/compression config at startup.
2. Pass the explicit context length into the context compressor.
3. When compression happens, extract the latest handoff summary and active task state.
4. Write a bounded local handoff file.
5. When a brand-new chat starts, prepend the latest handoff to the first user message.
6. If a large request fails with vague context-like errors, trigger compression instead of retrying blindly.

Read the design note:

- [`docs/mechanism.md`](docs/mechanism.md)

Read the implementation guide:

- [`docs/implementation-guide.md`](docs/implementation-guide.md)

See a safe toy handoff:

- [`examples/live_handoff.example.md`](examples/live_handoff.example.md)

## What this repo is not

This is not a dump of my private Hermes directory.

It intentionally does not include:

- auth files;
- `.env` files;
- API keys;
- cookies;
- session JSON;
- request dumps;
- private memories;
- real user handoff content;
- private provider/base URL config.

## Public-safety checklist

Before publishing any local adaptation of this pattern, verify that you are only publishing:

- clean README/docs;
- public-safe pseudocode or snippets;
- synthetic handoff examples;
- config templates with placeholder values.

Never publish raw local runtime files.

## Files

```text
.
├── README.md
├── config.example.yaml
├── docs/
│   ├── mechanism.md
│   └── implementation-guide.md
├── examples/
│   └── live_handoff.example.md
├── scripts/
│   └── sanitize_handoff.py
└── LICENSE
```

## License

MIT.
