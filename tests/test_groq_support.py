"""Feature 06 acceptance checks; no live keys, requests, or Anki writes."""

import io
import json
from concurrent.futures import Future
from itertools import product
from urllib.error import HTTPError, URLError
import unittest
from unittest.mock import Mock, patch

import test_image_provider_settings as existing

load = existing.load
AIProvider = load("application.dto.AIProvider").AIProvider
ProviderService = load("application.services.AIProviderService").AIProviderService
Router = load("application.services.ProviderAIService").ProviderAIService
AIService = load("application.services.AIService").AIService
CardService = load("application.services.CardService").CardService
VocabCard = load("application.dto.VocabCard").VocabCard
AIModel = load("application.dto.AIModel").AIModel
errors = load("application.exceptions.ai_exceptions")
groq = load("infrastructure.GroqAIAdapter")
gemini = load("infrastructure.GeminiAIAdapter")
Request = load("controller.request.CreateCardRequest").CreateCardRequest
MODEL = "openai/gpt-oss-20b"
CARD = {"word_orig": "gato", "word_trans": "cat", "definition": "Un animal", "example": "El gato duerme."}


def response(data):
    result = Mock()
    result.__enter__ = Mock(return_value=io.StringIO(json.dumps(data)))
    result.__exit__ = Mock(return_value=False)
    return result


class GeminiDiscoveryTests(unittest.TestCase):
    def test_only_listed_structured_models_with_generation_across_pages(self):
        adapter = gemini.GeminiPromptAdapter(Mock())
        first = "models/gemini-3.1-flash-lite"
        second = "models/gemini-3.5-flash-lite"
        generation = {"supportedGenerationMethods": ["generateContent"]}
        pages = [
            {"models": [
                {"name": first, "displayName": "Flash Lite", **generation},
                {"name": first + "-image", **generation},
                {"name": second + "-preview", **generation},
            ], "nextPageToken": "more"},
            {"models": [
                {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["countTokens"]},
                {"name": second, **generation},
            ]},
        ]
        with patch.object(adapter, "_send_request", side_effect=pages):
            models = adapter.get_available_models()
        self.assertEqual([(m.id, m.display_name) for m in models],
                         [(first, "Flash Lite"), (second, second)])

    def test_no_matching_models(self):
        adapter = gemini.GeminiPromptAdapter(Mock())
        data = {"models": [{"name": "models/other", "supportedGenerationMethods": ["generateContent"]}]}
        with patch.object(adapter, "_send_request", return_value=data):
            self.assertEqual(adapter.get_available_models(), [])


class GroqAdapterTests(unittest.TestCase):
    def setUp(self):
        self.credentials = Mock()
        self.credentials.get_api_key.return_value = "test-secret"
        self.adapter = groq.GroqAIAdapter(self.credentials)

    def test_discovery_filters_audio_safety_unknown_and_inactive_models(self):
        ids = [*sorted(self.adapter.STRUCTURED_MODELS), "whisper-large-v3", "tts-model", "openai/gpt-oss-safeguard-20b", "unknown"]
        data = {"data": [{"id": model} for model in ids] + [{"id": MODEL, "active": False}]}
        with patch.object(groq, "urlopen", return_value=response(data)) as send:
            models = self.adapter.get_available_models()
        self.assertEqual({m.id for m in models}, self.adapter.STRUCTURED_MODELS)
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, self.adapter.BASE_URL + "/models")
        self.assertEqual(request.get_header("User-agent"), "ankiweb_cards (Anki vocabulary add-on)")
        self.assertEqual(request.unredirected_hdrs["Authorization"], "Bearer test-secret")
        self.assertNotIn("Authorization", request.headers)
        self.assertNotIn("test-secret", request.full_url)
        self.assertEqual(send.call_args.kwargs["timeout"], 15)
        self.credentials.get_api_key.assert_called_once_with(existing.CredentialType.GROQ)

    def test_structured_request_uses_selected_model_schema_and_language_prompt(self):
        data = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(CARD)}}]}
        with patch.object(groq, "urlopen", return_value=response(data)) as send:
            card = AIService(self.adapter).run_prompt("gato", MODEL, "Finnish")
        self.assertEqual(card.model_dump(), CARD)
        request = send.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, self.adapter.BASE_URL + "/chat/completions")
        self.assertEqual(request.get_header("User-agent"), "ankiweb_cards (Anki vocabulary add-on)")
        self.assertEqual(payload["model"], MODEL)
        self.assertIn("Source language: Finnish", payload["messages"][0]["content"])
        self.assertIn("Target language: English", payload["messages"][0]["content"])
        schema = VocabCard.model_json_schema()
        schema["additionalProperties"] = False
        self.assertEqual(payload["response_format"]["json_schema"], {"name": "VocabCard", "strict": True, "schema": schema})
        self.assertEqual(send.call_args.kwargs["timeout"], 60)

    def test_forbidden_diagnostics_only_log_known_values(self):
        for header, body, expected in (
            ("application/json; charset=utf-8", b'{"error":{"code":"model_permission_blocked_org","message":"test-secret"}}', "application/json code=model_permission_blocked_org"),
            ("application/json", b'{"error":{"code":"test-secret"}}', "application/json code=unknown"),
            ("application/json", b"test-secret", "application/json code=unreadable"),
            ("text/html", b"<html>test-secret</html>", "text/html code=unknown"),
            ("text/plain", b"error code: 1010", "text/plain code=1010"),
            ("test-secret", b"test-secret", "other code=unknown"),
        ):
            error = HTTPError("https://example.test", 403, "test-secret",
                              {"Content-Type": header}, io.BytesIO(body))
            with self.subTest(header=header), patch.object(groq, "urlopen", side_effect=error):
                with self.assertLogs(groq.logger, level="DEBUG") as logs:
                    with self.assertRaises(errors.AIServiceError) as caught:
                        self.adapter.get_available_models()
                self.assertEqual(caught.exception.reason, errors.AIFailureReason.ACCESS_DENIED)
                self.assertEqual(logs.records[0].getMessage(), f"Groq discovery HTTP 403 content_type={expected}")
                self.assertNotIn("test-secret", str(logs.output))

    def test_forbidden_diagnostic_read_failure_preserves_generation_error(self):
        error = HTTPError("https://example.test", 403, "denied",
                          {"Content-Type": "application/json"}, io.BytesIO())
        error.read = Mock(side_effect=TimeoutError("test-secret"))
        with patch.object(groq, "urlopen", side_effect=error), self.assertLogs(groq.logger, level="DEBUG") as logs:
            with self.assertRaises(errors.AIServiceError) as caught:
                self.adapter.run_ai("test-secret", MODEL, VocabCard)
        error.read.assert_called_once_with(4096)
        self.assertEqual(caught.exception.reason, errors.AIFailureReason.ACCESS_DENIED)
        self.assertEqual(logs.records[0].getMessage(), "Groq generation HTTP 403 content_type=application/json code=unreadable")

    def test_http_and_connection_errors_use_existing_safe_messages(self):
        reasons = {400: "INVALID_RESPONSE", 401: "INVALID_API_KEY", 403: "ACCESS_DENIED", 422: "INVALID_RESPONSE", 429: "REQUEST_LIMIT", 408: "TEMPORARY_PROBLEM", 503: "TEMPORARY_PROBLEM", 404: "UNEXPECTED"}
        for code, reason in reasons.items():
            with self.subTest(code=code), patch.object(groq, "urlopen", side_effect=HTTPError("https://example.test", code, "test-secret", {}, io.BytesIO(b"test-secret"))) as send:
                with self.assertRaises(errors.AIServiceError) as caught:
                    self.adapter.get_available_models()
                self.assertEqual(caught.exception.reason, getattr(errors.AIFailureReason, reason))
                self.assertNotIn("test-secret", str(caught.exception))
                self.assertEqual(send.call_count, 1)
        for error in (URLError("test-secret"), TimeoutError(), OSError()):
            with patch.object(groq, "urlopen", side_effect=error):
                with self.assertRaises(errors.AIServiceError) as caught:
                    self.adapter.get_available_models()
                self.assertEqual(caught.exception.reason, errors.AIFailureReason.CONNECTION_ERROR)

    def test_missing_and_unreadable_keys_never_make_requests(self):
        for value, reason in ((None, "MISSING_API_KEY"), (existing.CredentialStoreError("test-secret"), "CREDENTIAL_STORE")):
            self.credentials.get_api_key.side_effect = value if isinstance(value, Exception) else None
            self.credentials.get_api_key.return_value = value
            with patch.object(groq, "urlopen") as send:
                with self.assertRaises(errors.AIServiceError) as caught:
                    self.adapter.get_available_models()
                self.assertEqual(caught.exception.reason, getattr(errors.AIFailureReason, reason))
                send.assert_not_called()

    def test_invalid_responses_and_incomplete_output_are_rejected(self):
        for data in ({}, {"data": {}}, {"data": [None]}, {"data": [{"id": []}]}, []):
            with patch.object(groq, "urlopen", return_value=response(data)):
                with self.assertRaises(errors.AIServiceError) as caught:
                    self.adapter.get_available_models()
                self.assertEqual(caught.exception.reason, errors.AIFailureReason.INVALID_RESPONSE)
        for content in ("invalid json", "{}", json.dumps({**CARD, "example": 12}), None):
            data = {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}
            with patch.object(groq, "urlopen", return_value=response(data)):
                with self.assertRaises(errors.AIServiceError):
                    self.adapter.run_ai("prompt", MODEL, VocabCard)
        for data in ({}, {"choices": []}, {"choices": [{"finish_reason": "length", "message": {"content": json.dumps(CARD)}}]}):
            with patch.object(self.adapter, "_send_request", return_value=data):
                with self.assertRaises(errors.AIServiceError):
                    self.adapter.run_ai("prompt", MODEL, VocabCard)


class ProviderRoutingTests(unittest.TestCase):
    def setUp(self):
        self.config = {}
        self.keys = {"gemini": "gemini-key", "groq": "groq-key"}
        self.credentials = Mock()
        def read(credential):
            value = self.keys.get(credential.value)
            if isinstance(value, Exception):
                raise value
            return value
        self.credentials.get_api_key.side_effect = read
        self.adapters = {provider: Mock() for provider in AIProvider}
        for provider, adapter in self.adapters.items():
            adapter.get_available_models.return_value = [AIModel(provider.value, provider.value)]
            adapter.run_ai.return_value = VocabCard(**CARD)
        self.settings = ProviderService(lambda: dict(self.config), self.config.update)
        self.router = Router(self.adapters, self.settings, self.credentials)

    def test_defaults_saved_selection_restart_and_no_fallback(self):
        for saved in (None, "invalid", "gemini", "groq"):
            for states in product((False, True, None), repeat=2):
                with self.subTest(saved=saved, states=states):
                    self.config["ai_provider"] = saved
                    for provider, status in zip(AIProvider, states):
                        self.keys[provider.value] = "key" if status else existing.CredentialStoreError() if status is None else None
                        self.adapters[provider].reset_mock()
                    statuses = dict(zip(AIProvider, states))
                    selected = self.settings.get_provider(statuses)
                    restarted = Router(self.adapters, self.settings, self.credentials)
                    if statuses[selected] is True:
                        self.assertEqual(restarted.get_available_models()[0].id, selected.value)
                        restarted.run_ai("prompt", selected.value, VocabCard)
                    else:
                        with self.assertRaises(errors.AIServiceError) as caught:
                            restarted.get_available_models()
                        reason = "CREDENTIAL_STORE" if statuses[selected] is None else "MISSING_API_KEY"
                        self.assertEqual(caught.exception.reason, getattr(errors.AIFailureReason, reason))
                        self.assertEqual(isinstance(caught.exception, errors.NoAIKeysError), states == (False, False))
                    for provider in AIProvider:
                        if provider != selected:
                            self.adapters[provider].get_available_models.assert_not_called()
                            self.adapters[provider].run_ai.assert_not_called()

    def test_switch_requires_fresh_models_and_failed_discovery_clears_previous(self):
        self.router.get_available_models()
        self.settings.save_provider(AIProvider.GROQ)
        with self.assertRaises(errors.AIServiceError):
            self.router.run_ai("prompt", "gemini", VocabCard)
        self.assertEqual(self.router.get_available_models()[0].id, "groq")
        self.router.run_ai("prompt", "groq", VocabCard)
        self.adapters[AIProvider.GROQ].get_available_models.side_effect = errors.AIServiceError(errors.AIFailureReason.REQUEST_LIMIT)
        with self.assertRaises(errors.AIServiceError):
            self.router.get_available_models()
        with self.assertRaises(errors.AIServiceError):
            self.router.run_ai("prompt", "groq", VocabCard)
        self.adapters[AIProvider.GEMINI].run_ai.assert_not_called()

    def test_failed_generation_never_falls_back_or_creates_card(self):
        for provider in AIProvider:
            for adapter in self.adapters.values():
                adapter.reset_mock()
            self.settings.save_provider(provider)
            self.router.get_available_models()
            images, repository = Mock(), Mock()
            self.adapters[provider].run_ai.side_effect = errors.AIServiceError(errors.AIFailureReason.INVALID_RESPONSE)
            result = CardService(AIService(self.router), images, repository).process_word(Request(word="gato", model_id=provider.value, deck_name="Deck"))
            self.assertFalse(result.success)
            self.assertEqual(result.error, errors.AIFailureReason.INVALID_RESPONSE.value)
            images.fetch_image.assert_not_called()
            repository.add_card.assert_not_called()
            for other in AIProvider:
                if other != provider:
                    self.assertEqual(self.adapters[other].mock_calls, [])
            self.adapters[provider].run_ai.side_effect = None

    def test_config_failure_and_empty_models_prevent_any_generation(self):
        settings = ProviderService(Mock(side_effect=RuntimeError("SECRET")), Mock())
        router = Router(self.adapters, settings, self.credentials)
        with self.assertRaises(errors.AIServiceError) as caught:
            router.get_available_models()
        self.assertEqual(str(caught.exception), errors.AIFailureReason.UNEXPECTED.value)
        for adapter in self.adapters.values():
            self.assertEqual(adapter.mock_calls, [])
        self.adapters[AIProvider.GEMINI].get_available_models.return_value = []
        self.assertEqual(self.router.get_available_models(), [])
        with self.assertRaises(errors.AIServiceError):
            self.router.run_ai("prompt", "gemini", VocabCard)
        self.adapters[AIProvider.GEMINI].run_ai.assert_not_called()

    def test_invalid_groq_content_stops_before_images_or_note_writes(self):
        self.settings.save_provider(AIProvider.GROQ)
        other = Mock()
        adapter = groq.GroqAIAdapter(self.credentials)
        router = Router({AIProvider.GROQ: adapter, AIProvider.GEMINI: other}, self.settings, self.credentials)
        with patch.object(adapter, "_send_request", side_effect=[
            {"data": [{"id": MODEL}]},
            {"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]},
        ]):
            router.get_available_models()
            images, repository = Mock(), Mock()
            result = CardService(AIService(router), images, repository).process_word(Request(word="gato", model_id=MODEL, deck_name="Deck"))
        self.assertFalse(result.success)
        self.assertEqual(result.error, errors.AIFailureReason.INVALID_RESPONSE.value)
        images.fetch_image.assert_not_called()
        repository.add_card.assert_not_called()
        self.assertEqual(other.mock_calls, [])

    def test_both_real_adapters_preserve_card_image_and_language_workflow(self):
        for provider, module, adapter_class, model in (
            (AIProvider.GROQ, groq, groq.GroqAIAdapter, MODEL),
            (AIProvider.GEMINI, gemini, gemini.GeminiPromptAdapter, "models/gemini-3.8-flash"),
        ):
            with self.subTest(provider=provider):
                self.settings.save_provider(provider)
                adapter = adapter_class(self.credentials)
                other = Mock()
                router = Router({provider: adapter, **{p: other for p in AIProvider if p != provider}}, self.settings, self.credentials)
                models = {"data": [{"id": model}]} if provider == AIProvider.GROQ else {"models": [{"name": model, "supportedGenerationMethods": ["generateContent"]}]}
                generated = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(CARD)}}]} if provider == AIProvider.GROQ else {"candidates": [{"content": {"parts": [{"text": json.dumps(CARD)}]}}]}
                images, repository = Mock(), Mock()
                images.fetch_image.return_value = b"image"
                with patch.object(module, "urlopen", side_effect=[response(models), response(generated)]) as send:
                    router.get_available_models()
                    result = CardService(AIService(router), images, repository).process_word(Request(word="gato", model_id=model, deck_name="Deck", source_language="Finnish"))
                self.assertTrue(result.success)
                self.assertIn("Finnish", send.call_args.args[0].data.decode())
                images.fetch_image.assert_called_once_with("cat")
                command = repository.add_card.call_args.args[0]
                self.assertEqual(command.image_data, b"image")
                self.assertEqual(command.deck_name, "Deck")
                self.assertEqual(other.mock_calls, [])


class GroqPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        existing.ImageProviderDialogTests.setUpClass()
        cls.module = existing.ImageProviderDialogTests.panel_module

    def test_welcome_missing_key_errors_empty_and_successful_models(self):
        for failure in (errors.NoAIKeysError(), errors.AIServiceError(errors.AIFailureReason.MISSING_API_KEY), errors.AIServiceError(errors.AIFailureReason.CREDENTIAL_STORE), errors.AIServiceError(errors.AIFailureReason.INVALID_RESPONSE)):
            panel, future = Mock(), Future()
            future.set_exception(failure)
            self.module.CardTab._apply_model_result(panel, future)
            if isinstance(failure, errors.NoAIKeysError):
                panel._show_welcome_state.assert_called_once()
            else:
                panel._show_model_error.assert_called_once_with(str(failure))
                panel._show_welcome_state.assert_not_called()
        for models in ([], [AIModel(MODEL, MODEL)]):
            panel, future = Mock(), Future()
            future.set_result(models)
            self.module.CardTab._apply_model_result(panel, future)
            if models:
                panel.model_dropdown.clear.assert_called_once()
                panel.model_dropdown.addItem.assert_called_once_with(MODEL, MODEL)
                panel._set_generation_enabled.assert_called_once_with(True)
            else:
                panel._show_model_error.assert_called_once_with(errors.AIFailureReason.NO_COMPATIBLE_MODELS.value)

    def test_reload_clears_models_and_disables_controls_before_background_work(self):
        panel = Mock()
        self.module.CardTab._load_models(panel)
        panel.model_dropdown.clear.assert_called_once()
        panel.model_dropdown.addItem.assert_called_once_with("Loading models...")
        panel._set_generation_enabled.assert_called_once_with(False)
        panel.api_button.setEnabled.assert_called_once_with(False)
        call = self.module.mw.taskman.run_in_background.call_args
        self.assertIs(call.args[0], panel.ai_model_controller.get_available_models)
        self.assertFalse(call.kwargs["uses_collection"])


if __name__ == "__main__":
    unittest.main()
