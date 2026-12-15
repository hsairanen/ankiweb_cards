import json
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from ..application.credentials.CredentialType import CredentialType
from ..application.port.CredentialRepository import CredentialRepository
from ..application.exceptions.image_exceptions import ImageServiceError


class PexelImageAdapter:
    BASE_URL = "https://api.pexels.com/v1/search"

    def __init__(self, credential_repository: CredentialRepository):
        self._credential_repository = credential_repository
        
    def fetch_image(self, word: str) -> bytes | None:
        api_key = self._credential_repository.get_api_key(CredentialType.PEXELS)
        
        # Return None if the API key is not available
        if not api_key:
            return None  
    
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

            photos = data.get("photos", [])
            if not photos:
                return None

            image_url = photos[0]["src"]["large"]
            if urlsplit(image_url).scheme != "https":
                raise ValueError("Expected an HTTPS image URL.")
            with urlopen(image_url, timeout=15) as response:
                return response.read()

        except Exception as e:
            raise ImageServiceError("An error occurred while fetching the image.") from e
