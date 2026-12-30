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
    AIServiceError,
    AIFailureReason,
)
from ..application.exceptions.credential_exceptions import (
    CredentialStoreError,
)

from ..application.dto.AIModel import AIModel

T = TypeVar("T", bound=BaseModel)


class GeminiPromptAdapter:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    # generateContent alone does not establish JSON schema support.
    STRUCTURED_MODELS = frozenset({
        "models/gemini-3.1-flash-lite",
        "models/gemini-3.5-flash-lite",
        "models/gemini-3.8-flash",
    })

    def __init__(self, credential_repository: CredentialRepository):
        self._credential_repository = credential_repository

    def _send_request(
        self, url: str, payload: dict | None = None, timeout: int = 15
    ) -> dict:
        
        try:
            api_key = self._credential_repository.get_api_key(
                CredentialType.GEMINI
            )
        except CredentialStoreError as exc:
            raise AIServiceError(AIFailureReason.CREDENTIAL_STORE) from exc

        if not api_key:
            raise AIServiceError(AIFailureReason.MISSING_API_KEY)

        request = Request(url)
        request.add_unredirected_header("x-goog-api-key", api_key)
        if payload is not None:
            request.data = json.dumps(payload).encode("utf-8")
            request.add_header("Content-Type", "application/json")

        try:
            with urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            if not isinstance(data, dict):
                raise AIServiceError(AIFailureReason.INVALID_RESPONSE)
            return data
        except HTTPError as exc:
            with exc:
                if exc.code == 429:
                    raise AIServiceError(AIFailureReason.REQUEST_LIMIT) from exc
                if exc.code == 401:
                    raise AIServiceError(AIFailureReason.INVALID_API_KEY) from exc
                if exc.code == 403:
                    raise AIServiceError(AIFailureReason.ACCESS_DENIED) from exc
                if exc.code == 400:
                    try:
                        error_body = exc.read()
                    except (OSError, HTTPException) as read_error:
                        raise AIServiceError(
                            AIFailureReason.CONNECTION_ERROR
                        ) from read_error

                    if b"API_KEY_INVALID" in error_body:
                        raise AIServiceError(
                            AIFailureReason.INVALID_API_KEY
                        ) from exc
                if exc.code == 408 or 500 <= exc.code < 600:
                    raise AIServiceError(AIFailureReason.TEMPORARY_PROBLEM) from exc
        
                raise AIServiceError(AIFailureReason.UNEXPECTED) from exc 
        except ValueError as exc:
            raise AIServiceError(AIFailureReason.INVALID_RESPONSE) from exc
        except (OSError, HTTPException) as exc:
            raise AIServiceError(AIFailureReason.CONNECTION_ERROR) from exc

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

        except (KeyError, IndexError, ValueError, TypeError, AttributeError) as exc:
            raise AIServiceError(AIFailureReason.INVALID_RESPONSE) from exc
        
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
                    if (
                        model["name"] in self.STRUCTURED_MODELS
                        and "generateContent" in model.get("supportedGenerationMethods", [])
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

        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise AIServiceError(AIFailureReason.INVALID_RESPONSE) from exc
