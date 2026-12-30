Read 'AGENTS.md' before starting.

# Feature 05 — AI Provider Selection and API Key Management

## Objective
Users can store API keys for multiple AI providers and select their preferred provider for flashcard
generation through the API Keys dialog.

## User Flow
1. The user clicks Manage API Keys.
2. The user enters an AI API key in the dedicated field.
3. The user selects the preferred AI provider using a radio button.
4. The user clicks Save.
5. The system stores the provided API keys and the selected AI provider.

## Functional Requirements

- The system must store each AI provider's API key independently in Windows Credential Manager.
- The user must be able to select exactly one AI provider using mutually exclusive radio buttons.
- The system must persist the selected AI provider so that it can be used for subsequent flashcard generation.
- The system must restore the previously selected AI provider if a saved selection exists.
- If no previous selection exists and exactly one AI provider has a stored API key, the system must select that provider.
- If no previous selection exists and both or neither provider has a stored API key, the system must select Gemini by default.
- The system must preserve the user's provider selection between Anki sessions in Anki add-on configurations.
- The user must be able to select an AI provider regardless of whether its API key is stored.
- If the system fails to save the selected AI provider, it must inform the user that the selection could not be saved.

## UI Requirements

- Display the heading "AI API keys" above the masked Gemini and Groq fields, in that order.
- Display a mutually exclusive radio button to the left of each AI provider's API key field.
- UI modifications should align with the UI considering different image providers 

## Scope Constraints

- Generating content using different AI providers is outside the scope of this specification.

## Acceptance Criteria

- The API Keys dialog displays a dedicated API key field for each supported AI provider.
- The user can store Gemini and Groq API keys independently in Windows Credential Manager.
- Exactly one AI provider can be selected at a time.
- A previously saved provider selection takes precedence over the default selection rules.
- If no previous selection exists, the provider with the only stored AI API key is selected.
- If no previous selection exists and both or neither provider has a stored API key, Gemini is selected.
- The user can select a provider without storing its API key.
- The user is informed if the provider selection cannot be saved.
- The selected AI provider is preserved between Anki sessions.
- Changing the selected AI provider does not require re-entering previously stored API keys.
- Leaving an API key field blank preserves the existing key.
- Each API key field independently displays its storage status.
- Clicking Cancel discards unsaved changes to API keys and provider selection.
- Existing Gemini keys remain accessible. Leave unsupported credential accounts untouched.
