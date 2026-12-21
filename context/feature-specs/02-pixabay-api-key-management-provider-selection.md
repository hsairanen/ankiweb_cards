Read 'AGENTS.md' before starting.

# Feature 02 — Image Provider Selection and API Key Management

## Objective
Users can store API keys for multiple image providers and select their preferred provider for flashcard
generation through the API Keys dialog.

## User Flow
1. The user clicks Manage API Keys.
2. The user enters a Pixabay API key in the dedicated field.
3. The user selects the preferred image provider using a radio button.
4. The user clicks Save.
5. The system stores the provided API keys and the selected image provider.

## Functional Requirements

- The system must store each image provider's API key independently in Windows Credential Manager.
- The user must be able to select exactly one image provider using mutually exclusive radio buttons.
- The system must persist the selected image provider so that it can be used for subsequent flashcard generation.
- The system must restore the previously selected image provider if a saved selection exists.
- If no previous selection exists and exactly one image provider has a stored API key, the system must select that provider.
- If no previous selection exists and both or neither provider has a stored API key, the system must select Pixabay by default.
- The system must preserve the user's provider selection between Anki sessions in Anki add-on configurations.
- The user must be able to select an image provider regardless of whether its API key is stored.
- If the system fails to save the selected image provider, it must inform the user that the selection could not be saved.

## UI Requirements

- Display the heading "Image bank API keys" below the Google Gemini API key field.
- Display the label "Pixabay API key" and its dedicated input field below the heading.
- Display the label "Pexels API key" and its dedicated input field below the Pixabay API key field.
- Display a mutually exclusive radio button to the left of each image provider's API key field.

## Scope Constraints

- Searching for and downloading images from Pixabay is outside the scope of this specification.

## Acceptance Criteria

- The API Keys dialog displays a dedicated API key field for each supported image provider.
- The user can store both Pixabay and Pexels API keys independently in Windows Credential Manager.
- Exactly one image provider can be selected at a time.
- A previously saved provider selection takes precedence over the default selection rules.
- If no previous selection exists, the provider with the only stored image API key is selected.
- If no previous selection exists and both or neither provider has a stored API key, Pixabay is selected.
- The user can select a provider without storing its API key.
- The user is informed if the provider selection cannot be saved.
- The selected image provider is preserved between Anki sessions.
- Changing the selected image provider does not require re-entering previously stored API keys.
- Leaving an API key field blank preserves the existing key.
- Each API key field independently displays its storage status.
- Clicking Cancel discards unsaved changes to API keys and provider selection.
- Existing Pexels API keys remain accessible after the update.
- Image bank API keys remain optional for flashcard generation.
