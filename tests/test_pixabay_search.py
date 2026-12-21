"""Feature 03 acceptance checks with fake HTTP, credentials, clock, and Anki."""

import importlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import types
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "pixabay_feature_test_addon"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package


def load(name):
    return importlib.import_module(f"{PACKAGE}.{name}")


module = load("infrastructure.PixabayImageAdapter")
Cache = load("infrastructure.PixabaySearchCache").PixabaySearchCache
ProviderService = load("application.services.ProviderImageService").ProviderImageService
Settings = load("application.services.ImageProviderService").ImageProviderService
Provider = load("application.dto.ImageProvider").ImageProvider
Credential = load("application.credentials.CredentialType").CredentialType
CredentialError = load("application.exceptions.credential_exceptions").CredentialStoreError
Reason = module.ImageFailureReason
CardService = load("application.services.CardService").CardService
VocabCard = load("application.dto.VocabCard").VocabCard
Request = load("controller.request.CreateCardRequest").CreateCardRequest
IMAGE_URL = "https://cdn.pixabay.com/photo/cat.jpg"
SECRET = "SECRET-PIXABAY-KEY"


def response(hits=None):
    return io.BytesIO(json.dumps({"hits": [{"webformatURL": IMAGE_URL}] if hits is None else hits}).encode())


class PixabayTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "user_files" / "cache.json"
        self.now = 1_000_000.0
        self.cache = Cache(self.path, lambda: self.now)
        self.credentials = Mock()
        self.credentials.get_api_key.return_value = SECRET
        self.adapter = module.PixabayImageAdapter(self.credentials, self.cache)
        self.opener = Mock()
        self.adapter._search_opener = self.opener
        self.download = self.enterContext(patch.object(module, "urlopen", side_effect=lambda *a, **k: io.BytesIO(b"image bytes")))
        self.enterContext(patch.object(module, "time", side_effect=lambda: self.now))
        self.opener.open.side_effect = lambda *a, **k: response()

    def generate(self):
        ai = Mock()
        ai.run_prompt.return_value = VocabCard(
            word_orig="gato", word_trans="cat", definition="Un animal", example="El gato duerme."
        )
        repository = Mock()
        service = CardService(ai, self.adapter, repository)
        result = service.process_word(Request(word="gato", model_id="model", deck_name="Spanish"))
        self.assertNotIn(SECRET, result.model_dump_json())
        return result, repository

    def test_search_parameters_first_image_download_and_card_command(self):
        self.opener.open.side_effect = lambda *a, **k: response([
            {"webformatURL": IMAGE_URL}, {"webformatURL": "https://cdn.pixabay.com/second.jpg"},
        ])
        result, repository = self.generate()
        self.assertTrue(result.success)
        self.assertIsNone(result.image_message)
        request = self.opener.open.call_args.args[0]
        self.assertEqual(urlsplit(request.full_url)._replace(query="").geturl(), module.PixabayImageAdapter.BASE_URL)
        self.assertEqual(parse_qs(urlsplit(request.full_url).query), {
            "q": ["cat"], "key": [SECRET], "lang": ["en"], "image_type": ["photo"],
            "orientation": ["horizontal"], "safesearch": ["true"], "per_page": ["3"],
        })
        self.assertEqual(self.opener.open.call_args.kwargs, {"timeout": 15})
        self.download.assert_called_once()
        self.assertEqual(self.download.call_args.args[0].full_url, IMAGE_URL)
        self.assertEqual(self.download.call_args.kwargs, {"timeout": 15})
        command = repository.add_card.call_args.args[0]
        self.assertEqual(command.image_data, b"image bytes")
        self.assertEqual(command.image_filename, "gato.jpg")
        self.assertNotIn(SECRET, repr(command))
        stored = self.path.read_text(encoding="utf-8")
        self.assertNotIn(SECRET, stored)
        self.assertNotIn("key", stored)
        self.assertNotIn("image bytes", stored)
        self.assertEqual(set(json.loads(stored)[0]), {"parameters", "image_url", "timestamp"})

    def test_restart_reuses_cache_without_renewing_timestamp(self):
        self.adapter.fetch_image("cat")
        original = self.path.read_bytes()
        self.now += Cache.TTL - 1
        restarted = module.PixabayImageAdapter(self.credentials, Cache(self.path, lambda: self.now))
        restarted._search_opener = self.opener
        self.assertEqual(restarted.fetch_image("cat"), b"image bytes")
        self.opener.open.assert_called_once()
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.download.call_count, 2)
        self.now += 1
        restarted.fetch_image("cat")
        self.assertEqual(self.opener.open.call_count, 2)

    def test_requests_identify_addon_and_keep_key_out_of_download(self):
        def search(request, timeout):
            if request.get_header("User-agent") != module.PixabayImageAdapter.USER_AGENT:
                raise HTTPError(request.full_url, 403, "Unidentified client", {}, None)
            self.assertEqual(request.get_header("Accept"), "application/json")
            return response()

        def download(request, timeout):
            self.assertEqual(request.get_header("User-agent"), module.PixabayImageAdapter.USER_AGENT)
            self.assertEqual(request.get_header("Accept"), "image/*")
            self.assertNotIn(SECRET, request.full_url)
            self.assertNotIn(SECRET, repr(request.header_items()))
            self.assertIsNone(request.get_header("Authorization"))
            return io.BytesIO(b"image bytes")

        self.opener.open.side_effect = search
        self.download.side_effect = download
        result, repository = self.generate()
        self.assertTrue(result.success)
        self.assertIsNone(result.image_message)
        self.assertEqual(repository.add_card.call_args.args[0].image_data, b"image bytes")
        # Cached results still use an identified, unauthenticated download request.
        self.assertEqual(self.adapter.fetch_image("cat"), b"image bytes")
        self.opener.open.assert_called_once()
        self.assertEqual(self.download.call_count, 2)

    def test_empty_success_is_cached_and_has_no_match_message(self):
        self.opener.open.side_effect = lambda *a, **k: response([])
        for _ in range(2):
            result, repository = self.generate()
            self.assertTrue(result.success)
            self.assertEqual(result.image_message, Reason.NO_MATCH.value)
            self.assertIsNone(repository.add_card.call_args.args[0].image_data)
        self.opener.open.assert_called_once()
        self.download.assert_not_called()

    def test_missing_or_unreadable_key_prevents_cache_access(self):
        self.adapter.fetch_image("cat")
        for error, expected in ((None, Reason.MISSING_API_KEY), (CredentialError("SECRET"), Reason.CREDENTIAL_STORE)):
            with self.subTest(expected=expected), patch.object(self.cache, "get") as get:
                self.credentials.get_api_key.return_value = None
                self.credentials.get_api_key.side_effect = error
                result, repository = self.generate()
                self.assertTrue(result.success)
                self.assertEqual(result.image_message, expected.value)
                self.assertIsNone(repository.add_card.call_args.args[0].image_data)
                get.assert_not_called()

    def test_failed_searches_are_not_cached_and_use_feature01_messages(self):
        failures = [
            (HTTPError("https://pixabay.com/api/?key=SECRET", code, "SECRET", {}, io.BytesIO(body)), reason)
            for code, body, reason in (
                (400, b"[ERROR] Invalid API key.", Reason.INVALID_API_KEY),
                (400, b"other bad parameter", Reason.UNEXPECTED),
                (401, b"", Reason.INVALID_API_KEY), (403, b"", Reason.ACCESS_DENIED),
                (429, b"", Reason.REQUEST_LIMIT), (408, b"", Reason.TEMPORARY_PROBLEM),
                (503, b"", Reason.TEMPORARY_PROBLEM), (302, b"", Reason.UNEXPECTED),
            )
        ] + [(URLError("SECRET"), Reason.TEMPORARY_PROBLEM), (TimeoutError("SECRET"), Reason.TEMPORARY_PROBLEM)]
        for error, reason in failures:
            with self.subTest(reason=reason, error=error):
                self.opener.open.side_effect = error
                result, repository = self.generate()
                self.assertTrue(result.success)
                self.assertEqual(result.image_message, reason.value)
                self.assertIsNone(repository.add_card.call_args.args[0].image_data)
                self.assertFalse(self.path.exists())
        self.download.assert_not_called()

    def test_malformed_responses_are_not_empty_successes_or_cached(self):
        for body in (b"not JSON", b"{}", b'{"hits": null}', b'{"hits": [{}]}', b'{"hits": {}}'):
            with self.subTest(body=body):
                self.opener.open.side_effect = lambda *a, **k: io.BytesIO(body)
                result, _ = self.generate()
                self.assertEqual(result.image_message, Reason.UNEXPECTED.value)
                self.assertFalse(self.path.exists())

    def test_download_failure_keeps_successful_search_cache(self):
        for failure in (URLError("SECRET"), TimeoutError("SECRET"), io.BytesIO(b"")):
            with self.subTest(failure=failure):
                self.download.side_effect = [failure]
                result, _ = self.generate()
                self.assertTrue(result.success)
                self.assertEqual(result.image_message, Reason.TEMPORARY_PROBLEM.value)
        self.opener.open.assert_called_once()

    def test_cache_io_failures_and_corruption_allow_success(self):
        for method in ("read_text", "write_text", "replace", "mkdir"):
            with self.subTest(method=method), patch.object(Path, method, side_effect=OSError("SECRET")):
                result, _ = self.generate()
                self.assertTrue(result.success)
                self.assertIsNone(result.image_message)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("corrupted JSON", encoding="utf-8")
        self.assertEqual(self.adapter.fetch_image("cat"), b"image bytes")

    def test_every_access_prunes_all_expired_entries_preserving_fresh_entries(self):
        self.cache.put({"q": "old1"}, IMAGE_URL, self.now)
        self.cache.put({"q": "old2"}, None, self.now)
        self.now += Cache.TTL - 1
        self.cache.put({"q": "fresh"}, None, self.now)
        self.now += 1
        self.assertEqual(self.cache.get({"q": "unrelated"}), (False, None))
        self.assertEqual([entry["parameters"] for entry in json.loads(self.path.read_text())], [{"q": "fresh"}])
        self.now += Cache.TTL
        self.cache.put({"q": "new"}, IMAGE_URL, self.now)
        self.assertEqual([entry["parameters"] for entry in json.loads(self.path.read_text())], [{"q": "new"}])

    def test_different_queries_do_not_share_cache(self):
        self.adapter.fetch_image("cat")
        self.adapter.fetch_image("dog")
        self.assertEqual(self.opener.open.call_count, 2)

    def test_nonsecret_image_query_parameters_are_preserved(self):
        url = IMAGE_URL + "?width=640"
        self.opener.open.side_effect = lambda *a, **k: response([{"webformatURL": url}])
        self.assertEqual(self.adapter.fetch_image("cat"), b"image bytes")
        self.download.assert_called_once()
        self.assertEqual(self.download.call_args.args[0].full_url, url)
        self.assertEqual(self.download.call_args.kwargs, {"timeout": 15})

    def test_existing_media_workflow_stores_offline_image_independently_of_cache(self):
        notes = types.ModuleType("anki.notes")
        note = {}
        notes.Note = Mock(return_value=note)
        with patch.dict(sys.modules, {"anki.notes": notes}):
            collection_adapter = load("infrastructure.AnkiCollectionAdapter").AnkiCollectionAdapter
        collection = Mock()
        collection.models.by_name.return_value = {"name": "existing"}
        collection.decks.id_for_name.return_value = 7
        media_path = Path(self.directory.name) / "media" / "gato-renamed.jpg"

        def write_media(filename, data):
            self.assertEqual(filename, "gato.jpg")
            media_path.parent.mkdir()
            media_path.write_bytes(data)
            return media_path.name

        collection.media.write_data.side_effect = write_media
        repository = collection_adapter(collection, load("application.config").load_addon_config())
        ai = Mock()
        ai.run_prompt.return_value = VocabCard(
            word_orig="gato", word_trans="cat", definition="Un animal", example="El gato duerme."
        )
        service = ProviderService(
            {Provider.PIXABAY: self.adapter, Provider.PEXELS: Mock()},
            Settings(lambda: {"image_provider": "pixabay"}, Mock()), self.credentials,
        )
        result = CardService(ai, service, repository).process_word(
            Request(word="gato", model_id="model", deck_name="Spanish")
        )
        self.assertTrue(result.success)
        self.assertIsNone(result.image_message)
        self.assertEqual(note["Front"], '<img src="gato-renamed.jpg"><br>Un animal (cat)')
        collection.add_note.assert_called_once_with(note, 7)
        collection.save.assert_called_once()
        self.now += Cache.TTL
        self.cache.get({"q": "unrelated"})
        self.assertEqual(json.loads(self.path.read_text()), [])
        self.assertEqual(media_path.read_bytes(), b"image bytes")
        self.assertNotIn("https://", note["Front"])

    def test_authenticated_search_redirects_are_disabled(self):
        adapter = module.PixabayImageAdapter(self.credentials, self.cache)
        handlers = [handler for handler in adapter._search_opener.handlers if isinstance(handler, module.HTTPRedirectHandler)]
        self.assertEqual(len(handlers), 1)
        self.assertIsInstance(handlers[0], module._NoRedirect)
        self.assertIsNone(handlers[0].redirect_request(None, None, 302, "", {}, "https://other.example/"))

    def test_unsafe_image_urls_are_neither_downloaded_nor_cached(self):
        for url in ("http://cdn.pixabay.com/cat.jpg", f"https://example.test/{SECRET}.jpg", "https://example.test/cat.jpg?key=secret"):
            with self.subTest(url=url):
                self.opener.open.side_effect = lambda *a, **k: response([{"webformatURL": url}])
                result, _ = self.generate()
                self.assertEqual(result.image_message, Reason.UNEXPECTED.value)
                self.assertFalse(self.path.exists())
        self.download.assert_not_called()


class ProviderRoutingTests(unittest.TestCase):
    def test_defaults_saved_selection_unknown_keys_and_no_fallback(self):
        for pixabay in (False, True, None):
            for pexels in (False, True, None):
                for saved in (None, "pixabay", "pexels"):
                    with self.subTest(pixabay=pixabay, pexels=pexels, saved=saved):
                        credentials = Mock()

                        def get_key(kind):
                            value = pixabay if kind == Credential.PIXABAY else pexels
                            if value is None:
                                raise CredentialError("SECRET")
                            return "key" if value else None

                        credentials.get_api_key.side_effect = get_key
                        adapters = {provider: Mock() for provider in Provider}
                        settings = Settings(lambda: {"image_provider": saved}, Mock())
                        service = ProviderService(adapters, settings, credentials)
                        expected = Provider(saved) if saved else settings.default_provider(pixabay, pexels)
                        adapters[expected].fetch_image.side_effect = module.ImageServiceError(Reason.TEMPORARY_PROBLEM)
                        with self.assertRaises(module.ImageServiceError):
                            service.fetch_image("cat")
                        adapters[expected].fetch_image.assert_called_once_with("cat")
                        for provider in Provider:
                            if provider != expected:
                                adapters[provider].fetch_image.assert_not_called()

    def test_configuration_read_failure_does_not_contact_either_provider(self):
        adapters = {provider: Mock() for provider in Provider}
        service = ProviderService(adapters, Settings(Mock(side_effect=OSError("SECRET")), Mock()), Mock())
        with self.assertRaises(load("application.exceptions.settings_exceptions").ImageProviderSettingsError):
            service.fetch_image("cat")
        for adapter in adapters.values():
            adapter.fetch_image.assert_not_called()


if __name__ == "__main__":
    unittest.main()
