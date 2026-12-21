"""Word validation checks without Anki or external service calls."""

import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "word_validation_test_addon"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package

CardController = importlib.import_module(
    f"{PACKAGE}.controller.cardController"
).CardController
CreateCardRequest = importlib.import_module(
    f"{PACKAGE}.controller.request.CreateCardRequest"
).CreateCardRequest


class WordValidationTests(unittest.TestCase):
    def test_accepts_letters_with_other_characters_and_preserves_input(self):
        for word in ("gato", "  hola mundo  ", "¿qué?", "l'amour", "bien-estar", "a123!", "¡ñ!", "猫🐈", "a\u0301"):
            with self.subTest(word=word):
                service = Mock()
                request = CreateCardRequest(deck_name="Spanish", word=word, model_id="model")

                result = CardController(service).on_generate_clicked(request)

                service.process_word.assert_called_once_with(request)
                self.assertIs(result, service.process_word.return_value)

    def test_rejects_input_without_letters_before_calling_service(self):
        for word in ("", "   ", "123", "¿?!-_'", "123 🐈 !", "\u0301"):
            with self.subTest(word=word):
                service = Mock()
                request = CreateCardRequest(deck_name="Spanish", word=word, model_id="model")

                result = CardController(service).on_generate_clicked(request)

                self.assertFalse(result.success)
                self.assertEqual(result.error, "Please enter a word containing at least one letter.")
                service.process_word.assert_not_called()
