"""Feature 04 checks using controlled configuration, provider, and Qt fakes."""

import importlib
from concurrent.futures import Future
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "language_feature_test_addon"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package


def load(name):
    return importlib.import_module(f"{PACKAGE}.{name}")


languages = load("application.services.LanguageService")
SettingsError = load("application.exceptions.settings_exceptions").LanguageSettingsError
Request = load("controller.request.CreateCardRequest").CreateCardRequest
AIService = load("application.services.AIService").AIService
CardService = load("application.services.CardService").CardService
CardController = load("controller.cardController").CardController
VocabCard = load("application.dto.VocabCard").VocabCard
EXPECTED_LANGUAGES = (
    "Dutch", "Estonian", "Finnish", "French", "German", "Italian",
    "Norwegian", "Polish", "Portuguese", "Spanish", "Swedish",
)


class LanguageSettingsTests(unittest.TestCase):
    def test_defaults_and_supported_languages(self):
        self.assertEqual(languages.SUPPORTED_LANGUAGES, EXPECTED_LANGUAGES)
        for config in (None, {}, {"source_language": "unsupported"}, {"source_language": []}):
            service = languages.LanguageService(lambda: config, Mock())
            self.assertEqual(service.get_language(), "Spanish")
        self.assertEqual(Request(deck_name="Deck", word="gato", model_id="model").source_language, "Spanish")

    def test_all_selections_survive_restart_and_preserve_other_settings(self):
        config = {"image_provider": "pexels", "templates": {"front": "existing"}}
        for language in EXPECTED_LANGUAGES:
            service = languages.LanguageService(lambda: dict(config), config.update)
            service.save_language(language)
            restarted = languages.LanguageService(lambda: dict(config), config.update)
            self.assertEqual(restarted.get_language(), language)
            self.assertEqual(config, {"image_provider": "pexels", "templates": {"front": "existing"}, "source_language": language})

    def test_configuration_failures_are_safe_and_failed_readback_is_reported(self):
        for read, write in (
            (Mock(side_effect=RuntimeError("SECRET")), Mock()),
            (lambda: {}, Mock(side_effect=RuntimeError("SECRET"))),
            (lambda: {}, Mock()),
        ):
            with self.subTest(read=read, write=write):
                service = languages.LanguageService(read, write)
                with self.assertRaises(SettingsError) as caught:
                    service.save_language("Finnish")
                self.assertNotIn("SECRET", str(caught.exception))
        with self.assertRaises(SettingsError) as caught:
            languages.LanguageService(Mock(side_effect=RuntimeError("SECRET")), Mock()).get_language()
        self.assertNotIn("SECRET", str(caught.exception))

    def test_all_languages_change_only_source_prompt_and_use_english_image_query(self):
        adapter, images, repository = Mock(), Mock(), Mock()
        adapter.run_ai.return_value = VocabCard(
            word_orig="word", word_trans="English translation",
            definition="Definition", example="Example",
        )
        service = CardService(AIService(adapter), images, repository)
        baseline = """
        Identify the most common meaning of the word in Spanish 
        and translate it into English. Explain the word clearly and learner-friendly
        way in Spanish and give an example sentence in Spanish.
        
        Word: word
        Source language: Spanish
        Target language: English
        """
        for language in EXPECTED_LANGUAGES:
            with self.subTest(language=language):
                result = CardController(service).on_generate_clicked(Request(
                    deck_name="Deck", word="word", model_id="model", source_language=language,
                ))
                self.assertTrue(result.success)
                adapter.run_ai.assert_called_with(baseline.replace("Spanish", language), "model", VocabCard)
                images.fetch_image.assert_called_with("English translation")
                self.assertEqual(repository.add_card.call_args.args[0].deck_name, "Deck")


class Widget:
    def __init__(self, text=""):
        self.value = text
        self.items = []
        self.enabled = True
        self.currentTextChanged = Mock()
        self.clicked = Mock()

    def __getattr__(self, name):
        return Mock()

    def addItems(self, items):
        self.items.extend(items)

    def setCurrentText(self, text):
        self.value = text

    def currentText(self):
        return self.value

    def setEnabled(self, enabled):
        self.enabled = enabled

    def text(self):
        return self.value


class LanguagePanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        aqt = types.ModuleType("aqt")
        aqt.mw = Mock()
        aqt.mw.col.decks.all_names.return_value = ["Deck"]
        qt = types.ModuleType("aqt.qt")
        for name in ("QDialog", "QWidget", "QLineEdit", "QVBoxLayout", "QLabel", "QPushButton", "QComboBox", "QDialogButtonBox", "QHBoxLayout", "QRadioButton", "QButtonGroup"):
            setattr(qt, name, Widget)
        with patch.dict(sys.modules, {"aqt": aqt, "aqt.qt": qt}):
            cls.panel_module = load("ui.card_tab")
        cls.mw = aqt.mw

    def panel(self, service):
        return self.panel_module.CardTab(Mock(), Mock(), Mock(), service)

    def test_dropdown_order_default_position_and_matching_states(self):
        config = {}
        service = languages.LanguageService(lambda: dict(config), config.update)
        labels = []
        with patch.object(self.panel_module, "QLabel", side_effect=lambda text: labels.append(text) or Widget(text)):
            panel = self.panel(service)
        self.assertEqual(panel.language_dropdown.items, list(EXPECTED_LANGUAGES))
        self.assertEqual(panel.language_dropdown.currentText(), "Spanish")
        index = labels.index("Select the language you want to learn:")
        self.assertEqual(labels[index + 1], "Enter a word in the language you want to learn:")
        self.assertFalse(panel.language_dropdown.enabled)  # Model loading.
        for enabled in (True, False, True):
            panel._set_generation_enabled(enabled)
            self.assertEqual(panel.language_dropdown.enabled, panel.deck_dropdown.enabled)
        panel._show_welcome_state()
        self.assertFalse(panel.language_dropdown.enabled)
        panel._show_model_error("Unavailable")
        self.assertFalse(panel.language_dropdown.enabled)

    def test_selection_saved_on_change_restored_and_unchanged_after_generation(self):
        config = {"image_provider": "pixabay"}
        service = languages.LanguageService(lambda: dict(config), config.update)
        panel = self.panel(service)
        panel.language_dropdown.currentTextChanged.connect.assert_called_once_with(panel._handle_language_changed)
        for language in EXPECTED_LANGUAGES:
            panel.language_dropdown.setCurrentText(language)
            panel._handle_language_changed(language)
            self.assertEqual(self.panel(service).language_dropdown.currentText(), language)
            panel.word_input.value = "word"
            panel.model_dropdown.currentData = Mock(return_value="model")
            panel._handle_generate_clicked()
            self.assertFalse(panel.language_dropdown.enabled)
            work, finished = self.mw.taskman.run_in_background.call_args.args
            panel.card_controller.on_generate_clicked.return_value = Mock(success=True, image_message=None)
            future = Future()
            future.set_result(work())
            finished(future)
            request = panel.card_controller.on_generate_clicked.call_args.args[0]
            self.assertEqual(request.source_language, language)
            self.assertEqual(panel.language_dropdown.currentText(), language)
            self.assertTrue(panel.language_dropdown.enabled)
            self.assertEqual(config["image_provider"], "pixabay")

    def test_read_and_save_failures_reach_inline_feedback(self):
        service = Mock()
        service.get_language.side_effect = SettingsError("Read failed")
        panel = self.panel(service)
        self.assertEqual(panel.language_dropdown.currentText(), "Spanish")
        work, finished = self.mw.taskman.run_in_background.call_args.args
        future = Future()
        future.set_result([])
        with patch.object(panel.error_label, "setText") as feedback:
            finished(future)
            self.assertIn("Read failed", feedback.call_args.args[0])
        service.save_language.side_effect = SettingsError("Save failed")
        with patch.object(panel.error_label, "setText") as feedback:
            panel._handle_language_changed("Finnish")
            feedback.assert_called_once_with("Save failed")
