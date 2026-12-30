# Progress Tracker

## Current Phase

- Complete — Feature 06 implementation and automated verification; live Anki smoke check outstanding.

## Current Goal

- Implemented `context/feature-specs/06-groq-support.md` using the saved AI provider for model discovery and generation, preserving language, credentials, Gemini, and image behavior.

## Completed

- [x] Updated README.md with installation, provider setup, a sample typing card, troubleshooting, privacy and Windows build instructions.

- [x] Limit Gemini discovery to listed Gemini 3.1 Flash-Lite, 3.5 Flash-Lite and 3.8 Flash models supporting `generateContent`. Added pagination, filtering and empty-list checks.

- [x] Identify Groq discovery and generation requests with the add-on User-Agent. Limit HTTP 403 diagnostics to fixed categories and recognized codes when debug logging is enabled.

- [x] Build both groups from provider enums, save nonblank keys by credential type, and resolve Gemini and Groq preferences from mapped statuses.

- [x] Read the project context and Feature 01 specification; inspected the image retrieval and generation flow.
- [x] Documented existing interface differences in `run_ai()` and `add_card()`; no runtime changes to those contracts.
- [x] Added provider-independent failure categories and classified Pexels retrieval failures, including credential access failures.
- [x] Carried fixed image failure messages through `VocabResult.image_message` into the existing success confirmation, with text-only fallback limited to retrieval.
- [x] Verified all seven specified scenarios, generic fallback, successful retrieval, safe messages, UI confirmation, and the unchanged save-failure boundary.
- [x] Updated architecture and UI context documentation.
- [x] Added 12 automated acceptance tests; `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` passed all 12.

- [x] Add independent Pixabay credentials using the existing secure credential repository.
- [x] Persist and restore the image provider using Anki add-on configuration, including default selection rules and safe save-failure feedback.
- [x] Add the image bank heading, three independently masked/status-aware key fields, and exclusive provider radio buttons.
- [x] Connect Save and Cancel while preserving blank keys and existing Pexels credentials; display safe preference-save failures alongside existing key-save feedback.
- [x] Verify Feature 02 acceptance criteria and Feature 01 regression checks; synchronize product, architecture, and UI context documentation.
- [x] Added 13 Feature 02 tests; `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` passed all 25 tests, including factory wiring and continued Pexels generation.

- [x] Add Pixabay photo search, first-result download, safe failures, and redirect protection.
- [x] Add a best-effort JSON cache in `user_files`, including empty results, expiration cleanup, and stable timestamps.
- [x] Route generation through Feature 02 selection/default rules without provider fallback.
- [x] Verify Feature 03 acceptance criteria and existing regressions; synchronize context documentation.
- [x] Added 16 Feature 03 acceptance tests and updated factory routing coverage; `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` passed all 41 tests.

- [x] Add the 11 supported languages and persist selection in Anki configuration, defaulting to Spanish.
- [x] Carry the source language through the generation request without changing the rest of the AI prompt or English image query.
- [x] Add the language dropdown above the word field with the deck selector's control states.
- [x] Verify language support and existing regressions; synchronize context documentation.
- [x] Add seven Feature 04 acceptance tests covering all languages, exact prompt substitutions, English image queries, settings preservation/restart, control states, unchanged selection after generation, and safe settings failures.

- [x] Add distinct AI credential types and provider settings with defaults, safe errors, readback verification, and preservation of unrelated configuration.
- [x] Wire provider settings through the credential controller and factory.
- [x] Add two masked, status-aware AI fields with an exclusive radio group independent of image selection; connect Save and Cancel.
- [x] Verify Feature 05 acceptance criteria and regressions; synchronize context documentation.
- [x] Verify all 11 Feature 05 checks, including saving Groq and reopening the dialog without changing Gemini or old ChatGPT credentials.

- [x] Feature 06: Add provider routing using Feature 05 preferences/defaults, selected credentials, safe errors, and no provider fallback.
- [x] Feature 06: Add Groq compatible model discovery and structured vocabulary generation validated against `VocabCard`.
- [x] Feature 06: Wire the factory and refresh model selection; distinguish neither-key welcome from selected-key errors.
- [x] Feature 06: Verify acceptance criteria and regressions with controlled fakes, and synchronize context documentation.

## In Progress

- None.

## Next Up

- Manual Feature 06 smoke check inside Anki with live Groq/Gemini keys: switch providers and confirm model refresh, generate with each provider and a selected source language, reopen/restart, and verify persisted selection and image behavior. Automated checks do not establish live service availability or linguistic quality.
- Manual Feature 05 smoke check inside Anki with Windows Credential Manager: save all AI keys, change the selection without re-entering keys, reopen/restart, confirm per-field status and independent image selection, and verify Cancel. Automated checks use controlled Qt/configuration/keyring fakes; no live credential-store or Anki writes were performed.
- Optional manual Feature 04 check inside Anki: select a language, generate a card, restart Anki, and confirm the language and generated content. Automated checks use controlled Qt/configuration/provider fakes rather than live Anki or AI calls.
- Existing regression failure outside Feature 06: image credential-error classification (`test_other_image_providers`). Image retrieval is outside Feature 06 scope and remains unchanged.
- Optional manual smoke check inside Anki: Save both image keys, change the provider without re-entering keys, reopen the dialog, restart Anki, and verify selection/status restoration and Cancel.
- Optional manual Feature 03 check inside Anki with live Pixabay/Pexels credentials, restart, and offline media display.

## Open Questions

- None.

## Architecture Decisions

- Feature 05 uses enum-driven fields for Gemini and Groq, followed by Pixabay and Pexels. Keep legacy Gemini access and leave unsupported credential accounts untouched.
- A single known stored AI key selects its provider by default. Otherwise Gemini is the default. Unknown credential status does not count as a stored key. A valid saved preference always wins. Feature 06 uses this selection for both model discovery and generation without fallback.
- Feature 06 routes through `ProviderAIService`, rejects stale models until successful discovery for the selected provider, and uses `NoAIKeysError` only when both keys are known absent. Groq intersects its live list with documented strict structured-output text models, derives the request schema from `VocabCard`, and validates responses locally. No protected files or dependencies changed.

- Feature 04 stores `source_language` in Anki add-on configuration when the selection changes, preserving unrelated entries. Missing or unsupported saved values default to Spanish. Settings failures use safe inline feedback; an unreadable preference uses Spanish for the current panel. No language detection or linguistic validation is added.

- Preserve the image adapter's `bytes | None` contract. Application image exceptions describe provider-independent failures; `None` means no matching image.
- Restrict fallback handling to image retrieval. Anki media and note persistence failures retain their existing behavior.
- Feature 02 originally stored the image provider for later integration. Feature 03 now uses that selection for generation, with the same credential-based defaults and no automatic provider fallback.
- Pixabay requests use `per_page=3`, the API's minimum, and download only the first result's `webformatURL`.
- The persistent cache stores only search parameters, the first download URL or an empty result, and the original timestamp. Its expiration never changes Anki media.

## Session Notes

- Gemini filtering (2026-12-30). 78 of 79 tests passed, including mocked Gemini discovery and generation. Only the previously documented image credential failure in `test_other_image_providers` remains. Live Gemini access and generation inside Anki are unverified.

- Groq HTTP 403 follow-up (2026-12-30). All 15 Groq tests passed with simulated HTTP, including request identification, diagnostic redaction, and failed response reads. Full discovery passed 76 of 77 tests with only the previously documented image credential error failure. Live confirmation of the reported 403 is outstanding. Enable DEBUG for the add-on's `infrastructure.GroqAIAdapter` logger to inspect the operation, content type category, and recognized error code if the denial persists.

- Feature 06 verification (2026-12-30): all 13 new acceptance tests passed. Coverage includes the saved/default/unknown-key matrix, restart, missing-key and welcome states, safe HTTP/connection/credential/configuration errors, compatible-model filtering, refresh and stale-model rejection, no provider fallback, schema validation before card writes, Finnish prompt preservation, English image queries, and both real adapters with mocked HTTP. Updated the Feature 05 factory assertion for provider routing. No live requests, credential-store writes, or Anki writes were performed.
- Final Feature 06 regression run: `.venv/Scripts/python.exe -B -m unittest discover -s tests -q` passed 74 of 75 tests. The only failure is the previously documented `test_other_image_providers` credential-store subcase; image code was not changed. `git diff --check` passed.
- Feature 05 verification (2026-12-30) passed all 24 provider settings tests. Full discovery passed 61 of 62 tests. The existing `test_other_image_providers` credential-store subcase still returns generic image feedback. Tests used simulated Qt, configuration and keyring services.
- Feature 05 preserves the existing Gemini account and legacy lookups, both image keys and image preference, source language, and unrelated configuration. Selection-only saves submit no keys. Each key and both preferences are saved independently, with collected safe failures still visible after model loading, including setup mode. No protected files or dependencies were changed.

- Feature 05 settings unit: all four automated checks passed, covering the full Gemini and Groq key-status default matrix, saved precedence/restart, safe configuration failures and readback verification, independent credential accounts, and legacy Gemini access. The existing credential adapter is unchanged.

- Feature 04 verification: `.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_language_support.py -v` passed all seven tests. Full discovery ran 51 tests: 49 passed, including every language-support test; the two existing failures listed above remain. Both were reproduced using the original `HEAD` card-service method in memory, without changing workspace files. `git diff --check` passed.
- Preserved pre-existing user edits to the word-field label and AI credential error text. No protected files were modified, no dependencies were added, and no live service or collection writes were performed.

- Updated word validation to allow special characters, numbers, and whitespace while requiring at least one Unicode letter before the card service runs. Input is passed through unchanged; rejected input uses the existing inline error feedback.
- Updated architecture, validation standards, and UI context to reflect the new requirement. Added acceptance checks for punctuation, numbers, accented/non-Latin letters, combining marks, blank input, and prevention of service calls for input without letters.
- Verification: `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` ran 44 tests: 43 passed, including both new word validation tests. The unrelated `test_dialog_fields_order_masks_exclusivity_and_status` failed because the existing API key dialog labels differ from its expected labels; those files were not changed for this task. Live Anki verification was not performed.

- Investigated reported Pixabay access-denied feedback: it originates from a search HTTP 403, before image download or Anki media persistence. Key storage and selected-provider wiring appear correct in code and existing tests.
- Added explicit, honest add-on `User-Agent` and content-specific `Accept` headers to Pixabay search and download requests to address a potential default-client compatibility issue. Existing key isolation, redirect protection, cache rules, and exact Feature 01 messages remain in place.
- Added regression coverage for identified search/download requests, key-free downloads, cache reuse, and card image bytes. Live Pixabay/Anki verification is still outstanding; header changes are a potential remedy, not a confirmed diagnosis of this user's 403.
- Verification: `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` passed all 42 tests after the request-header change.

- No protected files need modification.
- Use controlled fakes for Anki and external services during verification.
- No live provider requests or real Anki collection writes were performed during verification.
- Feature 02 preference checks passed for defaults, readback, saved-selection precedence, and preservation of other configuration values.
- Feature 03 checks passed for search filters, first-image download, safe failure messages, key checks before cache access, restart persistence, empty-result caching, failed-response exclusion, best-effort I/O, expiration cleanup on reads/writes, and unchanged timestamps on reuse.
- The existing collection adapter was exercised with a fake Anki collection and temporary media storage: the returned media filename was attached locally, collection save completed, and cache expiration left the stored image intact. Protected files were not changed.
- Anki and Qt are unavailable in this environment. UI and add-on manager checks use controlled stubs; credential checks exercise the existing adapter with a fake keyring backend. A real Windows Credential Manager/Anki smoke check was not performed.
