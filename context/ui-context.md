# UI Context

## Design Principles

- Keep flashcard creation inside Anki using its native Qt controls.
- Group setup, card creation, and feedback in one dockable panel.
- Show setup instructions when both AI API keys are known to be missing.
- Keep saved API keys hidden and mask new keys as the learner types.

## Color Palette

The add-on inherits Anki's Qt palette for most of the interface. Only the two inline status labels specify text colors.

| Purpose | Component | Color |
|---|---|---|
| Panel, dialog, and form controls | Standard Qt widgets | Inherited from Anki |
| Error messages | `error_label` | `red` |
| Card creation confirmation | `result_label` | `green` |

## Typography

- Use the default Qt font for labels, buttons, dropdowns, and text fields.
- Use larger, bold headings to establish a clear visual hierarchy.
- Organize instructional text into paragraphs and use bold formatting to emphasize important information and required inputs.

## Layout

- Stack the panel controls vertically using `QVBoxLayout`.
- Use 16 px outer margins and 16 px between sections. Leave 4 px between each form label and its control.
- Place the welcome message, when visible, above the API key button. Follow it with the model selector, deck selector, language selector, word field, status messages, and **Generate** button.
- Keep the controls at the top of the panel by placing flexible space below **Generate**.

## Core UI Components

### Tools Menu and Dockable Panel

- **Tools → Create AI cards** opens the `ankiweb_cards` panel on the right side of Anki.
- Selecting the menu item again brings the existing panel into focus.

### Welcome Message

- When both AI API keys are known to be missing, the existing welcome message explains that AI generates the card and the optional image library key enables images. A missing selected key with another provider key present shows the existing missing-key error. An unreadable selected key shows the credential-store error.
- The API key button reads **Set up API key**. The model selector displays **API key required**.
- The model selector, deck selector, language selector, word field, and **Generate** button remain disabled during setup.

### API Keys Dialog

- **Set up API key** and **Manage API Keys** open the same **API Keys** dialog.
- An **AI API keys** heading precedes two masked fields labeled **Gemini** and **Groq**. Each has a radio button to the left of its input, in an exclusive group independent of image selection. Exactly one AI provider is selected, even without a key. A valid saved preference wins; otherwise the only provider with a known stored key is selected, or Gemini when zero or multiple keys are known. Unreadable status does not count as a stored key.
- The **Image bank API keys** heading follows the AI fields, with the existing **Pixabay** and **Pexels** inputs and radio buttons.
- Save independently persists both provider preferences and all nonempty keys. AI preference failures use the existing inline error feedback, including after model reload. Blank fields preserve keys; Cancel saves neither keys nor preferences. AI preference persists between sessions; model discovery and generation use that provider for Feature 06 without automatic fallback.
- Each image provider has an exclusive radio button to the left of its input. Exactly one is selected, even without a stored key. A valid saved preference takes precedence; otherwise, the only provider with a known stored key is selected, or Pixabay when both/neither have one. An unreadable key has unknown status and is not treated as a known stored key.
- Save persists the selected provider in Anki add-on configuration and submits nonempty keys independently. Configuration failures appear in the existing inline error label. Cancel saves neither keys nor selection.
- Generation uses the saved provider or the same default selection rules. Image retrieval failures keep that provider selected and create a text-only card with the existing success feedback.
- Each field shows one of three placeholders depending on whether the add-on can read the stored key.

| Key status | Placeholder |
|---|---|
| Saved | Saved - leave blank to keep current key |
| Missing | No key saved |
| Unknown | Could not read credential store |

- **Save** submits only nonempty keys and reloads the model list. A blank field preserves the existing key.
- **Cancel** closes the dialog without saving changes.

### Flashcard Form

- **Available AI models:** lists compatible models from the resolved AI provider by display name. Save clears the previous list and reloads the provider's models before generation is enabled.
- **Select deck:** lists deck names from the current Anki collection in alphabetical order.
- **Select the language you want to learn:** appears immediately above the word field and lists Dutch, Estonian, Finnish, French, German, Italian, Norwegian, Polish, Portuguese, Spanish, and Swedish alphabetically. Spanish is selected on first use; subsequent sessions restore the last selection. Selection changes save immediately. Its enabled state always matches the deck selector, including setup, loading, errors, and generation. Preference failures use the existing inline error label.
- **Enter a word in the language you want to learn:** provides a single-line text field with the placeholder **Type a word...**
- The word field allows special characters, numbers, and spaces. Generation requires at least one Unicode letter; otherwise, show **Please enter a word containing at least one letter.** using the existing inline error feedback.
- **Generate** starts card creation using the selected model, deck, and word.

### Status Messages

- Errors and confirmations appear between the word field and **Generate**.
- Model loading errors distinguish access problems, quota limits, service failures, and the absence of compatible models.
- After successful generation, the confirmation includes the translated word.
- If image retrieval fails or no image is found, the same success confirmation appends the exact applicable message from Feature 01. No separate image error is displayed. Successful image retrieval adds no message.

## Interactions

- Model loading and card generation run in the background. The panel disables its form controls and API key button while either task runs.
- During model loading, the selector displays **Loading models...**. If loading fails, it displays **Models unavailable** and the learner can still open **Manage API Keys**.
- During card creation, the panel clears previous feedback and changes **Generate** to **Generating...**. When the task finishes, it restores the button label and controls and displays the result.
- The add-on uses text and control states for progress feedback. It defines no custom animations.

## Responsive Behavior

- The panel can dock on either side of Anki's main window.
- The single-column layout adjusts to the available panel width. Welcome text, errors, and confirmations wrap across lines.
- The **API Keys** dialog has a minimum width of 400 px.

## UI Modification Guidelines

- Reuse the Qt widgets provided by `aqt.qt` and preserve the inherited Anki styling.
- Keep the menu action and dock in `ui/menu_setup.py`, the form and its states in `ui/card_tab.py`, and the credential fields in `ui/api_key_dialog.py`.
- Preserve the existing control order, spacing, inline feedback, and API key masking.
