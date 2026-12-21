# Code Standards

## General

Apply these standards to new and modified code. Bring existing code into alignment as part of related work. Avoid project-wide refactoring solely to enforce these conventions.

- Give each function, class, and module a single responsibility.
- Address the cause of a problem and keep unrelated changes out of the fix.
- Follow the boundaries in [architecture-context.md](architecture-context.md) and the protected file rules in [ai-workflow-rules.md](ai-workflow-rules.md).
- Reuse existing abstractions and dependencies. Prefer the Python standard library when it covers the task.

## Python

- Use four spaces for indentation, `snake_case` for functions and variables, `PascalCase` for classes, and `UPPER_CASE` for constants and enum members.
- Prefix internal helpers and Qt event handlers with an underscore, as in `_load_models()` and `_handle_generate_clicked()`.
- Annotate parameters and return values. Use types such as `list[AIModel]`, `bytes | None`, and `None` for functions without a return value.
- Use relative imports within the add-on. Match the filename exactly, including capitalization, as in `from .controller.cardController import CardController`.
- Follow the surrounding package's naming conventions. UI modules use names such as `card_tab.py`, while service modules use names such as `CardService.py`.

## File Organization and Dependencies

| Location | Responsibility |
| --- | --- |
| `ui/` | Manage Anki menu actions, Qt widgets, background tasks, and user feedback. |
| `controller/` | Validate input and delegate requests to application services. Define request types in `controller/request/`. |
| `application/services/` | Coordinate generation, build prompts, and format card content. |
| `application/port/` | Define interfaces for AI, images, credentials, and collection access. |
| `application/dto/` | Define the data exchanged between services, adapters, and controllers. |
| `application/exceptions/` | Define errors that callers can handle independently of provider details. |
| `infrastructure/` | Implement provider requests, credential storage, and Anki collection writes. |
| `app_factory.py` | Construct adapters, services, and controllers and inject them through constructors. |

## AI Providers and Image Libraries

- Implement each AI provider through `AIAdapter` and each image library through `ImageAdapter`. Connect concrete adapters in `app_factory.py`.
- Keep authentication, endpoints, request formats, and response parsing inside each adapter. Application services should use the same interfaces regardless of provider.
- Return compatible models as `AIModel` objects and generated content as a validated `VocabCard`. Image adapters return image bytes or `None` when no image is available.
- Check both the port and its callers when integrating an adapter. The architecture context documents the existing `run_ai()` and `add_card()` signature differences.

## Data Models and Validation

- Pass UI input in frozen Pydantic request dataclasses such as `CreateCardRequest` and `SaveApiKeyRequest`.
- Validate the word in `CardController` before calling external services. Allow any characters, with at least one Unicode letter.
- Validate generated content against `VocabCard` before passing it to the card service. When a provider supports structured output, derive the requested schema from `VocabCard`. Keep field descriptions aligned with the prompt.
- Use frozen dataclasses for internal values such as `AIModel`, `AnkiCardCommand`, and `AddonConfig`.
- Return a `VocabResult` with the generated card on success or an error message for a handled generation failure.

## Anki and Qt

- Import Qt widgets from `aqt.qt`. Follow [ui-context.md](ui-context.md) for layout, styling, and control states.
- Read widget values before scheduling work. Use `mw.taskman.run_in_background` for model loading and card generation. Update widgets in completion callbacks.
- Use `uses_collection=False` for model discovery. Keep Anki's default collection handling for generation because it writes a note.
- Disable conflicting controls while a task runs. Restore the appropriate controls and show feedback when it finishes.

## External Services and Error Handling

- Keep HTTP requests in provider adapters. Use HTTPS, explicit timeouts, and `urllib` helpers for requests and query parameters.
- Translate provider failures into application exceptions. Handle specific exceptions such as `AIQuotaExceededError` before their base class, `AIServiceError`.
- Stop generation if AI content cannot be retrieved or validated. Allow a text-only card if the image library requires a key and none is configured, the search returns no images, or an `ImageServiceError` occurs.
- Surface `CredentialStoreError` separately from a missing key. A failed read does not establish whether a key exists.
- Explain the failure and suggest an appropriate corrective action when the cause is known. Keep credentials and raw provider responses out of user-facing messages.

## Credentials and Storage

- Use a distinct `CredentialType` for each provider that requires an API key. Store and retrieve keys through the credential repository. Keep secrets out of source code, configuration, logs, and user-facing messages.
- Transmit API keys through authentication headers whenever supported by the provider.
- If a provider requires API keys as URL query parameters, allow them only in HTTPS requests to the provider's designated API endpoint.
- Never log, persist, cache, or display URLs containing API keys.
- Disable automatic redirects for requests containing API keys in URL query parameters.
- Mask key input, preserve stored keys when fields are blank, and verify saved values by reading them back.
- Keep authentication headers out of redirected requests. With `urllib`, use `add_unredirected_header()` for these headers.
- Load the note type name and templates through `application/config.py`. Reuse the configured note type when it exists.
- Pass formatted fields and optional image bytes to the collection adapter in an `AnkiCardCommand`. Use Anki's media API and reference the filename it returns.
- Add the note to the selected deck through Anki's collection API. Report success only after the collection save completes.
