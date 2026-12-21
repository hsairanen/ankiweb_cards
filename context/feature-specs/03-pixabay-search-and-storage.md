Read 'AGENTS.md' before starting.

# Feature 03 - Pixabay Image Search and Storage

## Objective

When Pixabay is selected as the image provider, the system automatically searches for a relevant image, downloads it and attaches it to the generated flashcard.

## User Flow

1. The user selects Pixabay as the preferred image provider through the API Keys dialog.
2. The user enters a word and clicks Generate.
3. The system generates the vocabulary content.
4. The system searches Pixabay using the English translation
   of the word.
5. The system downloads a matching image when available.
6. The system stores the image in Anki's media collection and attaches it to the flashcard.
7. The system displays the flashcard creation success message.

## Functional Requirements

### Image Provider Selection

- The system must use the image provider determined by the selection and default rules defined in `02-pixabay-api-key-management-provider-selection.md`.
- The system must retrieve the API key associated with the selected image provider.
- The system must not switch to another image provider if image retrieval fails.
- The system must automatically remove all expired cache entries whenever the Pixabay cache is accessed.
- Reusing a cached search result must not extend its original 24-hour expiration period.

### Image Search

- The system must use the English translation of the generated word as the search query.
- The system must search for images using the Pixabay API.
- The system must restrict search results to photographs with a horizontal orientation.
- The system must enable SafeSearch.
- The system must select the first image returned by the search.
- The system must download only one image per flashcard.

### Image Download and Storage

- The system must download the selected image using the URL provided in the `webformatURL` response field.
- Downloaded images must follow the existing image storage and flashcard attachment workflow.

### Caching

- The system must cache successful Pixabay search responses for 24 hours, including searches that
  return no matching images.
- The system must reuse cached search results when an identical search is performed within 24 hours.
- The system must perform a new search when the cached result has expired.
- The cache must remain available between Anki sessions.
- The system must not cache API keys, authenticated request URLs or failed API responses.
- Expiration of cached search results must not affect images already stored in Anki's media collection.
- The system must verify that a Pixabay API key is available before accessing cached search results.
- A cache read or write failure must not prevent flashcard creation.
- The system must store cached search results in a local JSON file using Python's standard library.
- The cache file must be stored in the add-on's `user_files` directory.
- The system must store only the search parameters, search result data required for image retrieval,
  and the original search timestamp.
- The system must not cache downloaded image files.

#### API Key Security

- The system must follow the API key security requirements defined in `code-standards.md`.
- The Pixabay API key must be included only in Pixabay API search requests.

### Error Handling

- Image retrieval must follow the error handling requirements and user-facing messages defined in
  `01-error-handling.md`.
- The system must distinguish between an empty search result and an unsuccessful API request.

## Scope Constraints

- Limit implementation to integrating Pixabay into the existing image retrieval workflow.
- Preserve existing Pexels image retrieval behavior.
- Manual image selection and image previews are outside the scope of this feature.
- Automatic fallback between image providers is outside the scope of this feature.
- Changes to Anki's media storage and note creation behavior are outside the scope of this feature.

## Acceptance Criteria

- When Pixabay is selected and a valid API key is available, the system searches Pixabay using the
  English translation of the generated word.
- When Pexels is selected, the system continues retrieving images from Pexels.
- Only the selected image provider is contacted during flashcard generation.
- A matching Pixabay image is downloaded and attached to the generated flashcard when available.
- The downloaded image is stored in Anki's media collection and remains visible offline.
- Identical Pixabay searches within 24 hours reuse cached search results without sending a new
  search request.
- An expired cache entry results in a new search request.
- Cache expiration does not remove images attached to existing flashcards.
- A missing API key, unsuccessful image retrieval or an empty search result does not prevent flashcard
  creation.
- Image retrieval failures display the corresponding message defined in Feature 01-error-handling.md.
- Successful image retrieval displays only the standard flashcard creation success message.
- API keys are never exposed in logs, cached data, flashcards or user-facing messages.
- Cached search results remain available after restarting Anki.
- A successful search returning no matching images is cached for 24 hours.
- Failed API requests are not cached.
- Accessing the Pixabay cache removes all expired entries while preserving unexpired entries.
- Reusing a cached search result does not reset its expiration time.