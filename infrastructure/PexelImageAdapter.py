import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from ..application.credentials.CredentialType import CredentialType
from ..application.port.CredentialRepository import CredentialRepository
from ..application.exceptions.image_exceptions import ImageFailureReason, ImageServiceError
from ..application.exceptions.credential_exceptions import CredentialStoreError


class PexelImageAdapter:
    BASE_URL = "https://api.pexels.com/v1/search"

    def __init__(self, credential_repository: CredentialRepository) -> None:
        self._credential_repository = credential_repository
        
    def fetch_image(self, word: str) -> bytes | None:
        try:
            api_key = self._credential_repository.get_api_key(CredentialType.PEXELS)
        except CredentialStoreError as exc:
            raise ImageServiceError(ImageFailureReason.CREDENTIAL_STORE) from exc
        
        if not api_key:
            raise ImageServiceError(ImageFailureReason.MISSING_API_KEY)
    
        try:
            params = urlencode({
                "query": word,
                "per_page": 1,
                "orientation": "landscape"
            })
            request = Request(f"{self.BASE_URL}?{params}")
            request.add_unredirected_header("Authorization", api_key)
            with urlopen(request, timeout=15) as response:
                data = json.load(response)

        except HTTPError as exc:
            reason = {
                401: ImageFailureReason.INVALID_API_KEY,
                403: ImageFailureReason.ACCESS_DENIED,
                429: ImageFailureReason.REQUEST_LIMIT,
            }.get(exc.code, ImageFailureReason.UNEXPECTED)
            if exc.code == 408 or 500 <= exc.code <= 599:
                reason = ImageFailureReason.TEMPORARY_PROBLEM
            raise ImageServiceError(reason) from exc
        except (URLError, OSError) as exc:
            raise ImageServiceError(ImageFailureReason.TEMPORARY_PROBLEM) from exc
        except Exception as exc:
            raise ImageServiceError() from exc

        try:
            photos = data.get("photos", [])
            if not photos:
                return None

            image_url = photos[0]["src"]["large"]
            if urlsplit(image_url).scheme != "https":
                raise ValueError("Expected an HTTPS image URL.")
        except Exception as exc:
            raise ImageServiceError() from exc

        try:
            with urlopen(image_url, timeout=15) as response:
                image_data = response.read()
            if not image_data:
                raise ImageServiceError(ImageFailureReason.TEMPORARY_PROBLEM)
            return image_data

        except Exception as exc:
            raise ImageServiceError(ImageFailureReason.TEMPORARY_PROBLEM) from exc
