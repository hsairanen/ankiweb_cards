# Development workflow

## Approach

Build this project incrementally using a spec-driven workflow. Context files define what to build, how to build it and what the current state of progress is. Always implement against these specs - do not infer or invent behaviour from scratch.

## Scoping Rules

- Work on one feature unit at a time.
- Prefer small, verifiable increments over large speculative changes.
- Do not combine unrelated system boundaries in a
  single implementation step

## When to split work

Split an implementation step if it combines:
- UI changes and background task changes
- Behavior that is not clearly defined in the context files

If a change cannot be verified end to end quickly, the scope is too broad - split it.

## Handling Missing Requirements
- Do not invent product behavior that is not defined in the context files.
- If a requirement is ambiguious, resolve it in the relevant context file before implementing.
- If a requirement is missing, add it as an open question in progress-tracker.md before continuing.

## Protected Files

Do not modify the following unless explicitly instructed:

- `__init__.py` — Add-on initialization and bundled dependency loading.
- `manifest.json` — Add-on identity and package metadata.
- `requirements.txt` — External Python dependencies.
- `scripts/build.py` — Build and distribution configuration.
- `application/port/` — Interfaces defining contracts between the application and infrastructure layers.
- `infrastructure/CredentialAdapter.py` — Secure API key storage and retrieval.
- `infrastructure/AnkiCollectionAdapter.py` — Integration with Anki’s collection and persistent data.
- `build/` and `dist/` — Generated build artifacts and installation packages.
- `.venv/` and `vendor/` — Virtual environment and third-party library internals.
- `.gitignore` — Rules preventing sensitive and generated files from entering version control.

## Keeping Docs in sync

Update the relevant context file whenever implementation changes:
- Code conventions or standards
- Feature scope
- System architecture or boundaries

Progress state must reflect the actual state of the implementation, not the intended state.

## Before moving to the next unit
1. The current unit works end to end within its defined scope
2. No invariant defined in architecture-context.md was violated
3. progress-tracker.md reflects the completed work
