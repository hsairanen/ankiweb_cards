# AI Vocabulary Cards

Turn a word into a flashcard in Anki Desktop for Windows. Choose a language and a deck, enter a word, and let Gemini or Groq generate an English translation, a definition and an example sentence. You can also add a photo from Pixabay or Pexels.

## Example card

Enter **mariposa** with Spanish selected. A text-only card might look like this.

| Side | Content |
| --- | --- |
| Front | Insecto con cuatro alas de colores que vuela de flor en flor. (butterfly) |
| Back | mariposa (Una mariposa amarilla se posó sobre una flor.) |

When available, a photo appears above the definition. The default **AI Vocabulary Typing Test** template compares your typed answer with the entire back field, including the example sentence.

## Supported languages

Dutch, Estonian, Finnish, French, German, Italian, Norwegian, Polish, Portuguese, Spanish and Swedish.

The definition and example are in the language you select. The translation is always in English. Spanish is selected the first time you open the panel. Anki remembers your last language selection.

## Installation

You need Anki Desktop on **64-bit Windows**, an internet connection and one AI provider API key. The packaged add-on includes its Python dependencies.

- **From an `.ankiaddon` file** — Open **Tools → Add-ons → Install from file** and select the package.
- **With an AnkiWeb code** — Open **Tools → Add-ons → Get Add-ons** and enter the code from the add-on’s AnkiWeb listing.

Restart Anki, then open **Tools → Create AI cards**.

## Set up your API keys

An API key lets the add-on make requests using your account with a provider. Follow one of the AI provider links below, sign in and create a key. You can skip the image providers if you prefer text-only cards.

| Service | Choose one provider | What it does |
| --- | --- | --- |
| AI (required) | [Google Gemini](https://aistudio.google.com/apikey) or [Groq](https://console.groq.com/keys) | Generates the vocabulary content |
| Images (optional) | [Pixabay](https://pixabay.com/api/docs/) or [Pexels](https://www.pexels.com/api/) | Searches for a photo using the English translation |

Check your provider’s pricing and usage limits before generating cards. Requests may count toward a quota or incur charges.

1. In the **Create AI cards** panel, click **Set up API key** on first use or **Manage API Keys** to change your settings.
2. Under **AI API keys**, paste the key into the matching field and select the button beside that provider.
3. If you want photos, repeat the process under **Image bank API keys**.
4. Click **Save** and wait for the model list to load.

You can keep keys for multiple providers. To switch, select a provider and click **Save**. Leaving a field blank keeps its saved key. The add-on only uses the selected provider in each group and never switches automatically.

## Create your first card

1. Choose an available AI model and the deck where you want to save the card.
2. Select the language you are learning and enter one word in that language.
3. Click **Generate**. You can keep studying while the add-on works in the background.
4. Look for the confirmation in the panel. The card is already saved in the selected deck.

Open **Browse** in Anki to review the new card. Check the meaning, example and photo before studying, especially for words with several meanings.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| Anki asks for a key you already saved | Open **Manage API Keys** and check that the selected provider matches the saved key. |
| No compatible models appear | Check your connection and account permissions. Click **Save** to reload the list. Only compatible models are shown. |
| A listed model rejects a request | Check your account’s access and quota for that model. Try another listed model or wait for the limit to reset. |
| A key is invalid | Copy a fresh key from the provider, paste it into the matching field and click **Save**. |
| The card has no photo | Read the confirmation before trying again. A missing image key, a failed search or no match still produces a text-only card. Generating again can create a duplicate. |

To [report a problem on GitHub](https://github.com/hsairanen/ankiweb_cards/issues), include your Anki and Windows versions, the selected provider and model, the steps you took and the error message. Remove API keys and private information from reports and screenshots.

## Privacy and storage

- Windows Credential Manager stores your API keys. Anki’s add-on settings store your provider and language choices.
- The selected AI provider receives the word, language and instructions for generating the card.
- When you use an image provider, it receives the English translation as a search term. The add-on caches Pixabay search results locally for 24 hours, including searches with no matches.
- Anki stores the note in your collection and downloaded photos in your collection’s media folder. The add-on connects directly to the providers without a separate add-on server.

## Development

To build the package from source, use 64-bit Python 3.13 on Windows. Run this command from the repository root in PowerShell.

```powershell
py -3.13 scripts/build.py
```

The [build script](scripts/build.py) bundles the dependencies pinned in [requirements.txt](requirements.txt) and writes an `.ankiaddon` file to `dist/`.

To run the tests in a development environment with the dependencies installed, use the following command.

```powershell
python -B -m unittest discover -s tests -v
```

### Project structure

| Path | Responsibility |
| --- | --- |
| `__init__.py` and `app_factory.py` | Load bundled dependencies and connect the add-on components |
| `ui/` | Register the Tools menu action and display the panel and API key dialog |
| `controller/` | Validate input and handle requests from the interface |
| `application/` | Coordinate card generation, provider selection and settings |
| `infrastructure/` | Communicate with external providers, Windows Credential Manager and Anki |
| `tests/` | Check behavior with simulated services and Anki components |
