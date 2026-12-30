# Architecture Context

The add-on runs inside Anki Desktop on Windows. A dockable Qt panel collects a word, a source language, an AI model, and a destination deck. Application services coordinate vocabulary generation, optional image retrieval, and note creation. Anki owns the collection and media. The add-on has no separate server or database.

## Stack

| Layer | Technology | Role |
| --- | --- | --- |
| Host and UI | Python, Anki, `aqt.qt` | Menu action, dockable panel, API key dialog, and background tasks. |
| Data validation | Pydantic | Defines request types, the vocabulary response schema, and the generation result. |
| External services | Python `urllib` and `json` | Communicates with AI providers and image libraries over HTTPS. |
| Credentials | `keyring` | Reads and writes API keys through the system credential store on Windows. |
| Persistence | Anki collection and media APIs | Stores note types, notes, and downloaded images. |

## System Boundaries

The add-on uses ports and adapters. Services depend on interfaces in `application/port/`. The factory supplies concrete adapters through constructor arguments.

| Location | Responsibility |
| --- | --- |
| `__init__.py` and `ui/menu_setup.py` | Load bundled dependencies, register **Tools > Create AI cards**, and create or reopen a single dock. |
| `app_factory.py` | Build the panel on first use. Connect controllers, services, and adapters to the current collection and share one credential adapter across providers. |
| `ui/` | Read deck names directly from `mw.col`, collect input, schedule work, and display results. |
| `controller/` | Handle model, credential, and generation requests. Validate the word before calling the card service. |
| `application/services/` | Build the prompt, coordinate provider calls, format note fields, and return a `VocabResult` for generation. |
| `application/dto/` and `controller/request/` | Define the data passed between layers. Card and credential services consume request objects defined in the controller layer. |
| `application/exceptions/` | Define AI, image, and credential errors handled by the services and UI. |

### Ports and adapters

The factory connects one AI provider and two image libraries. Learners select a model from the connected AI provider. Each integration keeps its authentication, API requests, and response parsing in an adapter under `infrastructure/`.

Feature 02 adds independent Pixabay credentials and a saved image provider preference. `ImageProviderService` resolves the saved preference or the credential-based default and persists it through configuration read/write functions injected by the factory from Anki's add-on manager. `CredentialController` exposes these settings alongside key management. Only the nonsecret `image_provider` value is stored in Anki configuration; existing configuration entries are preserved. A failed settings read or save produces a fixed, safe error.

Feature 03 uses `ProviderImageService` to resolve the same preference/default rules for each generation and call only the selected adapter. Credential read failures count as unknown status for defaults; a failure reading the selected key retains the credential-store message. Selection/configuration failures produce the generic image message without provider fallback.

`PixabayImageAdapter` searches photographs with horizontal orientation and SafeSearch, then downloads the first `webformatURL`. Authenticated searches use only `https://pixabay.com/api/` and disable redirects. Downloads carry no API key. `PixabaySearchCache` stores only nonsecret search parameters, the first download URL (or no match), and the original timestamp in `user_files/pixabay_search_cache.json`. Every cache access removes all expired entries; hits never renew timestamps. Cache I/O failures are ignored and trigger live search as needed. The key is checked before cache access. Cached results persist for 24 hours independently of Anki media; image bytes are never cached here.

Pixabay search and download requests explicitly identify the add-on through `User-Agent` and send the appropriate `Accept` header. HTTP 403 feedback indicates a denied search request; it does not establish whether the cause is API permissions or server/network filtering.

| Port | Adapter role | Responsibility |
| --- | --- | --- |
| `AIAdapter` | AI provider | List compatible models and return vocabulary content validated against the requested schema. |
| `ImageAdapter` | Image library | Search by keyword and return image bytes or `None` when no image is available. |
| `CredentialRepository` | Credential storage | Read, save, verify, and delete provider keys through `CredentialAdapter`. |
| `CardRepository` | Anki collection | Resolve the deck and note type, write media, add a note, and save the collection through `AnkiCollectionAdapter`. |

The adapters do not inherit from the abstract ports. Two signatures differ from the declared contracts.

- `AIService` passes a prompt, model ID, and schema to the AI adapter's `run_ai()` method. The `AIAdapter` declaration omits the model ID.
- `CardRepository.add_card()` declares an integer return value. The collection adapter returns `None`, and the caller ignores the return value.

## Flashcard Generation

1. When the panel opens for the first time or the learner saves API keys, `CardTab` loads compatible models through `AIModelController`. If the AI provider's API key is missing, the panel enters setup mode.
2. **Generate** creates a `CreateCardRequest` with the word, source language, model ID, and deck name. `CardController` allows any characters and requires at least one Unicode letter before calling the card service.
3. `CardService` calls `AIService` with the selected model and source language from `CreateCardRequest`. The original word, definition, and example use that language; the translation remains English. Only the source-language prompt substitutions change.
4. The AI adapter validates the response against the `VocabCard` schema. Pydantic checks that `word_orig`, `word_trans`, `definition`, and `example` are present and are strings. This check does not assess linguistic accuracy or reject empty strings.
5. `ImageService` passes the English translation to the image library adapter as the search query. `CardService` assembles an `AnkiCardCommand` with the deck, formatted fields, and optional image.
6. The collection adapter adds the note and saves the collection. The panel displays the result when the background task finishes.

### Image retrieval feedback

- Image adapters classify known failures with provider-independent `ImageFailureReason` values carried by `ImageServiceError`. Pexels maps search HTTP 401 to an invalid key, 403 to access denied, 429 to request limits, and 408/5xx or connection failures to temporary problems. Download failures are temporary problems; unrecognized failures use the generic message. A successful empty search returns `None`.
- Pixabay uses the same categories, additionally recognizing its HTTP 400 invalid-key response. Malformed search responses are failures, not empty results, and are never cached. A successful search remains cached even if its later image download fails.
- `CardService` handles failures only around image retrieval, including credential-store and unexpected exceptions from other image providers. It saves a text-only card and returns the fixed, safe message in `VocabResult.image_message`. Successful retrieval leaves this field empty. Media persistence failures remain card creation failures.
- The UI appends `image_message` to the existing success confirmation; image retrieval failures never use the error label.

## Storage Model

- **Source language** - `LanguageService` reads and writes `source_language` through configuration functions injected by the factory from Anki's add-on manager. Supported languages are Dutch, Estonian, Finnish, French, German, Italian, Norwegian, Polish, Portuguese, Spanish, and Swedish. Spanish is the default for missing or unsupported values. Selection changes save immediately and verify readback while preserving unrelated settings. Read failures restore Spanish with safe inline feedback; save failures keep the current selection and show safe inline feedback. Language detection and linguistic validation are out of scope.

- **Configuration** - `application/config.py` reads the root `config.json` into an immutable `AddonConfig`. The settings describe the Anki note type and its templates. The learner selects the AI model in the panel.
- **Image provider preference** - Anki's add-on manager reads and writes `image_provider` (`pixabay` or `pexels`) in the add-on configuration. An absent or invalid value uses the credential-based defaults without writing until Save. Saved preferences override credential status. Exactly one known image key selects its provider; both/neither default to Pixabay. Unknown key status is not treated as a saved key. Saving verifies the value through a fresh configuration read and preserves unrelated entries. API keys never enter this configuration.
- **Credentials** - `keyring` stores each provider's key under the service `ankiweb_cards`, using its `CredentialType` value as the account name. The credential adapter also checks legacy account names where applicable. Saving verifies that the key can be read back. Provider access is checked separately when making requests.
- **Note type** - The adapter reuses **AI Vocabulary Typing Test** by name. If missing, it creates the note type with `Front` and `Back` fields and one template named **Card 1**. Changes to the configured templates do not update an existing note type.
- **Media** - When image bytes are available, the adapter requests the filename `{word_orig}.jpg` and uses the filename returned by Anki in the front field.

| Field | Stored content |
| --- | --- |
| `Front` | Optional image followed by the definition in the selected source language and the English translation in parentheses. |
| `Back` | Source word followed by the example sentence in parentheses. The configured templates use `{{type:Back}}` for the entire field. |

## Runtime Behavior and Invariants

- Model loading and card generation use `mw.taskman.run_in_background`. Model loading sets `uses_collection=False`. Generation uses the default collection handling. Completion callbacks update the panel.
- Invalid input or a failed AI response stops generation before any note is written.
- A missing image library API key, no matching images, or an image retrieval failure, including a credential store read failure, allows text-only flashcard creation. The success message explains why the image was not attached and suggests an appropriate corrective action when applicable.
- A credential store read failure for the required AI API key stops flashcard generation and displays an error message in the panel.
- Saving a blank API key field preserves the existing key. The dialog displays key status without revealing stored values.
- The adapter writes media before adding the note. If note creation fails, the service returns a failure result. It does not roll back an earlier media write.

## Packaging

`scripts/build.py` requires Python 3.13 on Windows x64. It installs the dependencies pinned in `requirements.txt` into a temporary `vendor/` directory and packages them with the source, configuration, and manifest in `dist/` as an `.ankiaddon` archive. At startup, `__init__.py` appends the bundled directory to Python's import path when present.
