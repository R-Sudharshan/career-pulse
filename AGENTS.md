# Working on CareerPulse

- Keep modules under roughly 200 lines and functions under 25 where practical.
- Prefer plain functions, dataclasses and Pydantic models. Name constants and use early returns.
- Only collectors and optional AI providers need interfaces. Add tables when a feature needs them.
- Write comments for non-obvious choices. Remove dead code, stubs and repetitive wrappers.
- Keep fetching, normalization, matching and notification separate.
- Poll a board once for all subscribers. Match new or changed jobs per user.
- Rules work without keys. Gate optional AI behind consent, enablement and rule relevance.
- Authenticate user routes. Validate DNS and redirects for every outbound user URL.
- Never log secrets or sync tokens. Encrypt provider keys and allow deletion.
- Use small React functions, hooks, Tailwind and local extension storage.
- Document dependencies and ambiguous choices in docs/DECISIONS.md.
- Mock network access in tests. Cover failure paths and user isolation.
- Run Ruff and Prettier before committing. Review the diff and simplify first.
- End each phase with verification, a small commit and an honest scope report.
