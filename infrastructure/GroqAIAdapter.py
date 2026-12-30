import json
import logging
from http.client import HTTPException
from typing import TypeVar
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from pydantic import BaseModel

from ..application.credentials.CredentialType import CredentialType
from ..application.dto.AIModel import AIModel
from ..application.exceptions.ai_exceptions import AIFailureReason, AIServiceError
from ..application.exceptions.credential_exceptions import CredentialStoreError
from ..application.port.CredentialRepository import CredentialRepository

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger(__name__)


class GroqAIAdapter:
    BASE_URL = "https://api.groq.com/openai/v1"
    USER_AGENT = "ankiweb_cards (Anki vocabulary add-on)"
    # Only documented strict structured-output text models, intersected with
    # the account's live model list. Audio and safety classifiers are excluded.
    STRUCTURED_MODELS = frozenset({
        "openai/gpt-oss-20b", "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b", "meta-models/muse-spark-open",
    })

    def __init__(self, credential_repository: CredentialRepository) -> None:
        self._credential_repository = credential_repository

    @staticmethod
    def _log_access_denied(error: HTTPError, operation: str) -> None:
        if not logger.isEnabledFor(logging.DEBUG):
            return

        # Never log arbitrary header values, response text, or provider messages.
        content_type = (error.headers or {}).get("Content-Type", "").partition(";")[0].strip().lower()
        if content_type not in ("application/json", "text/html", "text/plain"):
            content_type = "other"

        code = "unknown"
        try:
            if content_type == "application/json":
                data = json.loads(error.read(4096))
                detail = data.get("error") if isinstance(data, dict) else None
                value = detail.get("code") if isinstance(detail, dict) else None
                if value in ("model_permission_blocked_org", "model_permission_blocked_project"):
                    code = value
            elif content_type == "text/plain" and error.read(128).strip() == b"error code: 1010":
                code = "1010"
        except (OSError, HTTPException, ValueError, RecursionError):
            code = "unreadable"

        logger.debug("Groq %s HTTP 403 content_type=%s code=%s", operation, content_type, code)

    def _send_request(
        self, path: str, payload: dict | None = None, timeout: int = 15
    ) -> dict:
        try:
            api_key = self._credential_repository.get_api_key(CredentialType.GROQ)
        except CredentialStoreError as exc:
            raise AIServiceError(AIFailureReason.CREDENTIAL_STORE) from exc
        if not api_key:
            raise AIServiceError(AIFailureReason.MISSING_API_KEY)

        request = Request(f"{self.BASE_URL}/{path}")
        request.add_header("User-Agent", self.USER_AGENT)
        request.add_unredirected_header("Authorization", f"Bearer {api_key}")
        request.add_header("Accept", "application/json")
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
                if exc.code == 403:
                    self._log_access_denied(exc, "discovery" if payload is None else "generation")
                reason = {
                    400: AIFailureReason.INVALID_RESPONSE,
                    401: AIFailureReason.INVALID_API_KEY,
                    403: AIFailureReason.ACCESS_DENIED,
                    422: AIFailureReason.INVALID_RESPONSE,
                    429: AIFailureReason.REQUEST_LIMIT,
                }.get(exc.code, AIFailureReason.UNEXPECTED)
                if exc.code == 408 or 500 <= exc.code < 600:
                    reason = AIFailureReason.TEMPORARY_PROBLEM
                raise AIServiceError(reason) from exc
        except ValueError as exc:
            raise AIServiceError(AIFailureReason.INVALID_RESPONSE) from exc
        except (OSError, HTTPException) as exc:
            raise AIServiceError(AIFailureReason.CONNECTION_ERROR) from exc

    def get_available_models(self) -> list[AIModel]:
        data = self._send_request("models")
        try:
            models = data["data"]
            if not isinstance(models, list):
                raise ValueError("Invalid model list")
            compatible = []
            for model in models:
                model_id = model["id"]
                if not isinstance(model_id, str):
                    raise ValueError("Invalid model ID")
                if model_id in self.STRUCTURED_MODELS and model.get("active", True):
                    compatible.append(AIModel(id=model_id, display_name=model_id))
            return compatible
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise AIServiceError(AIFailureReason.INVALID_RESPONSE) from exc

    def run_ai(self, prompt: str, model_id: str, output_schema: type[T]) -> T:
        if model_id not in self.STRUCTURED_MODELS:
            raise AIServiceError(AIFailureReason.NO_COMPATIBLE_MODELS)
        schema = output_schema.model_json_schema()
        schema["additionalProperties"] = False
        payload = {
            "model": model_id,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": output_schema.__name__, "strict": True, "schema": schema,
                },
            },
            "temperature": 0.2,
        }
        data = self._send_request("chat/completions", payload, timeout=60)
        try:
            choice = data["choices"][0]
            if choice.get("finish_reason") != "stop":
                raise ValueError("Incomplete output")
            return output_schema.model_validate_json(choice["message"]["content"])
        except (KeyError, IndexError, ValueError, TypeError, AttributeError) as exc:
            raise AIServiceError(AIFailureReason.INVALID_RESPONSE) from exc
