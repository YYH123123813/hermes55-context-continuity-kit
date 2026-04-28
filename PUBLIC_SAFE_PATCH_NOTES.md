# Public-Safe Patch Notes

This repo publishes the mechanism, config shape, pseudocode, and a synthetic example. It intentionally does not publish raw local Hermes runtime files.

Safe extraction areas:

- context length override resolution;
- compression config keys;
- rollover compression decision;
- live handoff write/load/injection flow;
- generic context-pressure heuristic.

Never publish:

- raw `~/.hermes/config.yaml`;
- `~/.hermes/auth.json`;
- `.env` files;
- session JSON;
- request dumps;
- private memories;
- real user handoff content;
- cookies/tokens/API keys.
