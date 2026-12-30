Read 'AGENTS.md' before starting.

# Feature 04 — Language support

## Objective

Users can create flashcards in languages other than Spanish.

## User Flow

1. The user selects the language they want to learn.
2. The user enters a word in that language.
3. The user clicks Generate.
4. The system generates a flashcard in the selected language
   with an English translation.

## Functional Requirements

- The system must support the following languages:
  Dutch, Estonian, Finnish, French, German, Italian,
  Norwegian, Polish, Portuguese, Spanish, and Swedish.
- The system must use Spanish as the default language.
- The system must use the selected language as the source language
  in the AI prompt and leave the rest of the prompt unchanged.
- The system must continue to use the English translation
  as the image search query.
- The add-on must restore the last selected language when Anki restarts.

## Out of Scope

- Language detection and validation.

## UI Requirements

- Display a language dropdown immediately above
  the word input field.
- Label the dropdown Select the language you want to learn:
- Display supported languages in alphabetical order.
- Apply the same control states to the language dropdown as to the deck selector.

## Acceptance Criteria

- The language dropdown contains all 11 supported languages in alphabetical order.
- Spanish is selected by default on first use.
- The user can select any supported language.
- The generated translation is in English regardless of the selected language.
- Image retrieval uses the English translation.
- The selected language remains unchanged after flashcard generation.