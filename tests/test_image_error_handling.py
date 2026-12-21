"""Feature 01 acceptance checks without Anki, credentials, or network access."""

import importlib
import io
import json
from pathlib import Path
import sys
import types
import unittest
from concurrent.futures import Future
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "image_feature_test_addon"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package


def load(name):
    return importlib.import_module(f"{PACKAGE}.{name}")


exceptions = load("application.exceptions.image_exceptions")
Reason = exceptions.ImageFailureReason
ImageServiceError = exceptions.ImageServiceError
CredentialStoreError = load("application.exceptions.credential_exceptions").CredentialStoreError
adapter_module = load("infrastructure.PexelImageAdapter")
ImageService = load("application.services.ImageService").ImageService
CardService = load("application.services.CardService").CardService
VocabCard = load("application.dto.VocabCard").VocabCard
CreateCardRequest = load("controller.request.CreateCardRequest").CreateCardRequest


class ImageErrorHandlingTests(unittest.TestCase):
    def setUp(self):
        self.credentials = Mock()
        self.credentials.get_api_key.return_value = "SECRET-API-KEY"
        self.adapter = adapter_module.PexelImageAdapter(self.credentials)
        self.ai = Mock()
        self.ai.run_prompt.return_value = VocabCard(
            word_orig="gato", word_trans="cat", definition="Un animal", example="El gato duerme."
        )
        self.repository = Mock()
        self.service = CardService(self.ai, ImageService(self.adapter), self.repository)
        self.request = CreateCardRequest(deck_name="Spanish", word="gato", model_id="model")

    def generate(self, responses):
        with patch.object(adapter_module, "urlopen", side_effect=responses):
            return self.service.process_word(self.request)

    def assert_fallback(self, result, reason):
        self.assertTrue(result.success)
        self.assertIsNone(result.error)
        self.assertEqual(result.image_message, reason.value)
        self.repository.add_card.assert_called_once()
        self.assertIsNone(self.repository.add_card.call_args.args[0].image_data)
        self.assertNotIn("SECRET", result.model_dump_json())

    def search_response(self):
        return io.BytesIO(json.dumps({"photos": [{"src": {"large": "https://images.example/cat.jpg"}}]}).encode())

    def test_exact_spec_messages(self):
        spec = (ROOT / "context/feature-specs/01-error-handling.md").read_text(encoding="utf-8")
        for reason in Reason:
            with self.subTest(reason=reason):
                self.assertIn(reason.value, spec)

    def test_missing_key(self):
        self.credentials.get_api_key.return_value = None
        self.assert_fallback(self.generate([]), Reason.MISSING_API_KEY)

    def test_credential_store_failure(self):
        self.credentials.get_api_key.side_effect = CredentialStoreError("SECRET technical detail")
        self.assert_fallback(self.generate([]), Reason.CREDENTIAL_STORE)

    def test_search_http_failures(self):
        for status, reason in (
            (401, Reason.INVALID_API_KEY), (403, Reason.ACCESS_DENIED),
            (429, Reason.REQUEST_LIMIT), (408, Reason.TEMPORARY_PROBLEM),
            (500, Reason.TEMPORARY_PROBLEM), (503, Reason.TEMPORARY_PROBLEM),
            (400, Reason.UNEXPECTED), (404, Reason.UNEXPECTED),
        ):
            with self.subTest(status=status):
                self.repository.reset_mock()
                error = HTTPError("https://example.test", status, "SECRET response", {}, None)
                self.assert_fallback(self.generate([error]), reason)

    def test_connection_and_timeout_failures(self):
        for error in (URLError("SECRET"), TimeoutError("SECRET"), ConnectionError("SECRET")):
            with self.subTest(error=type(error)):
                self.repository.reset_mock()
                self.assert_fallback(self.generate([error]), Reason.TEMPORARY_PROBLEM)

    def test_no_matching_images(self):
        self.assert_fallback(self.generate([io.BytesIO(b'{"photos": []}')]), Reason.NO_MATCH)

    def test_download_failures(self):
        for failure in (
            HTTPError("https://example.test", 403, "SECRET", {}, None),
            URLError("SECRET"), TimeoutError("SECRET"), io.BytesIO(b""),
        ):
            with self.subTest(failure=type(failure)):
                self.repository.reset_mock()
                self.assert_fallback(self.generate([self.search_response(), failure]), Reason.TEMPORARY_PROBLEM)

    def test_unexpected_search_and_response_failures(self):
        for response in (RuntimeError("SECRET"), io.BytesIO(b"SECRET invalid JSON"), io.BytesIO(b'{"photos": [{}]}')):
            with self.subTest(response=type(response)):
                self.repository.reset_mock()
                self.assert_fallback(self.generate([response]), Reason.UNEXPECTED)

    def test_other_image_providers(self):
        for error, reason in (
            (ImageServiceError(Reason.ACCESS_DENIED), Reason.ACCESS_DENIED),
            (CredentialStoreError("SECRET"), Reason.CREDENTIAL_STORE),
            (RuntimeError("SECRET"), Reason.UNEXPECTED),
        ):
            with self.subTest(error=type(error)):
                self.repository.reset_mock()
                provider = Mock()
                provider.fetch_image.side_effect = error
                self.service.image_service = ImageService(provider)
                self.assert_fallback(self.service.process_word(self.request), reason)

    def test_successful_image(self):
        result = self.generate([self.search_response(), io.BytesIO(b"image bytes")])
        self.assertTrue(result.success)
        self.assertIsNone(result.image_message)
        self.assertEqual(self.repository.add_card.call_args.args[0].image_data, b"image bytes")

    def test_save_failure_is_not_image_fallback(self):
        self.repository.add_card.side_effect = RuntimeError("SECRET media failure")
        result = self.generate([self.search_response(), io.BytesIO(b"image bytes")])
        self.assertFalse(result.success)
        self.assertEqual(result.error, "Failed to create Anki card.")
        self.assertIsNone(result.image_message)

    def test_ui_success_confirmation(self):
        aqt = types.ModuleType("aqt")
        aqt.mw = Mock()
        qt = types.ModuleType("aqt.qt")
        for name in ("QDialog", "QWidget", "QLineEdit", "QVBoxLayout", "QLabel", "QPushButton", "QComboBox", "QDialogButtonBox", "QHBoxLayout", "QRadioButton", "QButtonGroup"):
            setattr(qt, name, Mock() if name not in ("QDialog", "QWidget") else object)
        with patch.dict(sys.modules, {"aqt": aqt, "aqt.qt": qt}):
            CardTab = load("ui.card_tab").CardTab
        for reason in (None, *Reason):
            with self.subTest(reason=reason):
                result = load("application.dto.VocabResult").VocabResult(
                    success=True, card=self.ai.run_prompt.return_value,
                    image_message=reason.value if reason else None,
                )
                future = Future()
                future.set_result(result)
                panel = Mock()
                CardTab._on_generation_finished(panel, future)
                expected = "A card generated successfully for the word 'cat'!"
                if reason:
                    expected += " " + reason.value
                panel.result_label.setText.assert_called_once_with(expected)
                panel.error_label.setVisible.assert_called_once_with(False)


if __name__ == "__main__":
    unittest.main()
