# Feature 06 - Groq Support

## Objective

Enable users to generate flashcard content using Groq as an alternative to Gemini.

## User Flow

1. The user selects Groq in the API Keys dialog and clicks Save.
2. The system displays compatible Groq models.
3. The user selects a model.
4. The user enters a word and clicks Generate.
5. The system generates the vocabulary content and creates
   the flashcard.
6. The system displays the flashcard creation confirmation.

## Functional Requirements

- The system must determine the AI provider according to the selection and default rules defined in
  `05-ai-provider-selection-api.md`.
- The system must use the selected AI provider for both model discovery and vocabulary generation.
- The system must retrieve the API key associated with the selected AI provider.
- The system must display only models compatible with vocabulary generation.
- The system must refresh the available models when the user saves a different AI provider.
- The system must use the selected model to generate vocabulary content.
- The system must validate generated content against the existing `VocabCard` schema.
- The system must preserve the existing language selection and vocabulary generation requirements.
- The system must not automatically switch AI providers if API key retrieval, model discovery, or content
  generation fails.
- The system must follow the API key security requirements defined in `code-standards.md`.
- The system must follow the existing AI error handling requirements and user-facing messages.

## Scope Constraints

- Limit implementation to integrating Groq into the
  existing AI workflow.
- Preserve existing Gemini functionality.
- Preserve existing API key management behavior.
- Changes to image retrieval, media storage, and note
  creation are outside the scope of this feature.

## Acceptance Criteria

- When Groq is selected, the model selector displays
  only compatible Groq models.
- When Gemini is selected, the model selector displays
  only compatible Gemini models.
- Changing the AI provider refreshes the model selector
  without requiring an Anki restart.
- The previously selected provider is used when the
  add-on is reopened.
- A valid Groq API key and a compatible selected model
  allow the user to generate a flashcard.
- Generated content follows the selected source language
  and existing vocabulary response schema.
- If the selected provider has no stored API key but
  another AI provider does, the system displays the
  existing missing API key error message.
- If neither AI provider has a stored API key, the
  system displays the existing welcome message.
- If no compatible models are available, the system
  displays the existing corresponding error message.
- Invalid credentials, request limits, connection errors,
  and invalid responses produce the corresponding
  existing error messages.
- A failed AI request does not trigger a request to
  another AI provider.
- Invalid AI-generated content prevents flashcard creation.
- Existing Gemini generation continues to work.
- Existing image retrieval behavior remains unchanged
  regardless of the selected AI provider.