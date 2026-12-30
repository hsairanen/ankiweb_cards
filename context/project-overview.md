# Responsive Portfolio Website

## Overview

This is an AI-powered Anki add-on that turns a single word in a selected language into a ready-to-study flashcard. Using AI and an external image library, the add-on automatically generates an English translation, a definition, a natural example sentence, and a relevant image, all directly within Anki. This allows learners to spend less time creating flashcards and more time studying.

## Goals

1. **Automize flashcard creation** in order that users can spend less time creating flashcards and more time studying.

## Core User Flow

1. The user stores API keys for an AI service and an image library (optional).
2. The user selects an Anki deck to which they want to add a flashcard.
3. The user selects an AI model she wants to use for content generation.
4. The user types a word for the flashcard they want to learn.
5. The user clicks generate.

## Core Features

- **AI-powered vocabulary generation** - AI turns a word in Dutch, Estonian, Finnish, French, German, Italian, Norwegian, Polish, Portuguese, Spanish, or Swedish into an English translation, a definition, and a natural example sentence in the selected language. Spanish is the default, and the last selected language is restored after restart.
- **Automatic image retrieval** - The add-on finds a relevant photo on the selected Pixabay or Pexels provider and attaches it to the flashcard when available.
- **Customizable deck and AI model selection** - Learners choose which AI model generates the content and which Anki deck receives the card.
- **Secure API key management** - The add-on stores AI and image library API keys in Windows Credential Manager.
- **AI provider preference** - Learners independently store Gemini and Groq keys and save an AI provider selection in the API Keys dialog. Model discovery and card generation use the selected provider without automatic fallback.
- **Image provider preference** - Learners store Pixabay and Pexels keys independently and select the image provider in the API Keys dialog. Generation uses that preference without switching providers on failure. Pixabay search results are cached locally for 24 hours.
- **Native integration with Anki** - Learners create and save flashcards directly in Anki without switching apps or importing files.

## Scope

### In Scope

- Generating flashcard content in multiple languages.
- Supporting multiple AI providers for vocabulary generation.
- Storing and managing API keys securely.
- Displaying clear error messages when external services are unavailable.

### Out of Scope

- Generating flashcards from files or word lists.
- Generating audio or providing pronunciation guidance.
- Developing a standalone web or mobile app.
- Supporting operating systems other than Windows.
- Translating the add-on’s navigation button labels into other languages.

## Success Criteria

- **Usability** - Learners can save API keys, choose an AI model and destination deck, and generate a flashcard from a single word within Anki. If generation fails, the error message explains what went wrong and what the learner can do next.
- **Responsiveness** - Learners can continue browsing decks and reviewing cards while the add-on generates a flashcard in the background.
- **Maintainability** - Developers can integrate new AI and image providers through the existing adapter interfaces without changing the core flashcard generation logic or adding new Python dependencies.
- **Content quality** - Generated flashcards contain an accurate translation, a learner-friendly definition, and a grammatically correct, natural example sentence.
- **Reliability** - Flashcard generation succeeds even when the image service is unavailable, provided that valid vocabulary content is generated.
- **Security** - API keys are stored securely in Windows Credential Manager and never exposed in source code, configuration files, or error messages.
- **Data validation** - AI-generated content is validated before a flashcard is saved, preventing incomplete or incorrectly structured cards.
- **Compatibility** - The add-on installs and functions correctly on supported Windows and Anki versions without requiring manual dependency installation.
- **Data integrity** - Generated flashcards are saved to the selected deck without modifying existing cards or unrelated collection data.
