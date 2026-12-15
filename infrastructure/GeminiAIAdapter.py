import json
from http.client import HTTPException
from typing import TypeVar, Type
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel

from ..application.credentials.CredentialType import CredentialType
from ..application.port.CredentialRepository import CredentialRepository
from ..application.exceptions.ai_exceptions import (
    AIAccessError,
    AIQuotaExceededError,
    AIServiceError,
    MissingApiKeyError,
)
from ..application.dto.AIModel import AIModel

T = TypeVar("T", bound=BaseModel)


class GeminiPromptAdapter:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, credential_repository: CredentialRepository):
        self._credential_repository = credential_repository

    def _send_request(
        self, url: str, payload: dict | None = None, timeout: int = 15
    ) -> dict:
        api_key = self._credential_repository.get_api_key(
            CredentialType.GEMINI
        )

        if not api_key:
            raise MissingApiKeyError()

        request = Request(url)
        request.add_unredirected_header("x-goog-api-key", api_key)
        if payload is not None:
            request.data = json.dumps(payload).encode("utf-8")
            request.add_header("Content-Type", "application/json")

        try:
            with urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            if not isinstance(data, dict):
                raise AIServiceError()
            return data
        except HTTPError as exc:
            with exc:
                if exc.code == 429:
                    raise AIQuotaExceededError() from exc
                if exc.code in (401, 403):
                    raise AIAccessError() from exc
                if exc.code == 400 and b"API_KEY_INVALID" in exc.read():
                    raise AIAccessError() from exc
            raise AIServiceError() from exc
        except (OSError, HTTPException, ValueError) as exc:
            raise AIServiceError() from exc

    # Generate vocabulary card
    def run_ai(
        self,
        prompt: str,
        model_id: str,
        output_schema: Type[T]
    ) -> T:

        url = f"{self.BASE_URL}/{model_id}:generateContent"

        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": output_schema.model_json_schema(),
                "temperature": 0.2
            }
        }

        try:
            data = self._send_request(url, payload, timeout=60)

            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(
                part["text"] for part in parts
                if "text" in part and not part.get("thought")
            )

            return output_schema.model_validate_json(text)

        except (KeyError, IndexError, ValueError, TypeError) as e:
            raise AIServiceError() from e

    # Fetch available Gemini models
    def get_available_models(self) -> list[AIModel]:

        url = f"{self.BASE_URL}/models"
        models = []
        params = {}

        try:
            while True:
                request_url = f"{url}?{urlencode(params)}" if params else url
                data = self._send_request(request_url)

                for model in data.get("models", []):
                    if "generateContent" in model.get(
                        "supportedGenerationMethods", []
                    ):
                        models.append(
                            AIModel(
                                id=model["name"],
                                display_name=(
                                    model.get("displayName")
                                    or model["name"]
                                )
                            )
                        )

                next_page = data.get("nextPageToken")

                if not next_page:
                    break

                params["pageToken"] = next_page

            return models

        except (KeyError, ValueError, TypeError, AttributeError) as e:
            raise AIServiceError() from e
