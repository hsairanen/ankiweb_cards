import json
from time import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from ..application.credentials.CredentialType import CredentialType
from ..application.exceptions.credential_exceptions import CredentialStoreError
from ..application.exceptions.image_exceptions import ImageFailureReason, ImageServiceError
from ..application.port.CredentialRepository import CredentialRepository
from .PixabaySearchCache import PixabaySearchCache


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self, req: Request, fp: object, code: int, msg: str, headers: object, newurl: str,
    ) -> None:
        return None


class PixabayImageAdapter:
    BASE_URL = "https://pixabay.com/api/"
    USER_AGENT = "ankiweb_cards (Anki vocabulary add-on)"

    def __init__(self, credential_repository: CredentialRepository, cache: PixabaySearchCache) -> None:
        self._credential_repository = credential_repository
        self._cache = cache
        self._search_opener = build_opener(_NoRedirect())

    def fetch_image(self, word: str) -> bytes | None:
        try:
            api_key = self._credential_repository.get_api_key(CredentialType.PIXABAY)
        except CredentialStoreError:
            raise ImageServiceError(ImageFailureReason.CREDENTIAL_STORE) from None
        if not api_key:
            raise ImageServiceError(ImageFailureReason.MISSING_API_KEY)

        parameters = {
            "q": word, "lang": "en", "image_type": "photo",
            "orientation": "horizontal", "safesearch": "true", "per_page": 3,
        }
        found, image_url = self._cache.get(parameters)
        if not found:
            timestamp = time()
            image_url = self._search(parameters, api_key)
            self._cache.put(parameters, image_url, timestamp)
        if image_url is None:
            return None

        try:
            self._validate_image_url(image_url, api_key)
            request = Request(image_url, headers={"User-Agent": self.USER_AGENT, "Accept": "image/*"})
            with urlopen(request, timeout=15) as response:
                image_data = response.read()
            if not image_data:
                raise ValueError("Empty image")
            return image_data
        except Exception:
            raise ImageServiceError(ImageFailureReason.TEMPORARY_PROBLEM) from None

    @staticmethod
    def _validate_image_url(image_url: str, api_key: str) -> None:
        url = urlsplit(image_url)
        if (url.scheme != "https" or not url.hostname or url.username or url.password
                or "key" in parse_qs(url.query) or url.fragment or api_key in unquote(image_url)):
            raise ValueError("Invalid image URL")

    def _search(self, parameters: dict[str, str | int], api_key: str) -> str | None:
        try:
            request = Request(
                f"{self.BASE_URL}?{urlencode({**parameters, 'key': api_key})}",
                headers={"User-Agent": self.USER_AGENT, "Accept": "application/json"},
            )
            with self._search_opener.open(request, timeout=15) as response:
                data = json.load(response)
            hits = data["hits"]
            if not isinstance(hits, list):
                raise ValueError("Invalid search results")
            if not hits:
                return None
            image_url = hits[0]["webformatURL"]
            self._validate_image_url(image_url, api_key)
            return image_url
        except HTTPError as exc:
            reason = {
                401: ImageFailureReason.INVALID_API_KEY,
                403: ImageFailureReason.ACCESS_DENIED,
                429: ImageFailureReason.REQUEST_LIMIT,
            }.get(exc.code, ImageFailureReason.UNEXPECTED)
            # Pixabay reports malformed/invalid keys as HTTP 400 with this text.
            if exc.code == 400:
                try:
                    if b"[ERROR] Invalid API key" in exc.read(1024):
                        reason = ImageFailureReason.INVALID_API_KEY
                except OSError:
                    pass
            if exc.code == 408 or 500 <= exc.code <= 599:
                reason = ImageFailureReason.TEMPORARY_PROBLEM
            raise ImageServiceError(reason) from None
        except (URLError, OSError):
            raise ImageServiceError(ImageFailureReason.TEMPORARY_PROBLEM) from None
        except Exception:
            raise ImageServiceError() from None
