from pydantic import BaseModel
from typing import TypeVar

from ..credentials.CredentialType import CredentialType
from ..dto.AIModel import AIModel
from ..dto.AIProvider import AIProvider
from ..exceptions.ai_exceptions import AIFailureReason, AIServiceError, NoAIKeysError
from ..exceptions.credential_exceptions import CredentialStoreError
from ..exceptions.settings_exceptions import AIProviderSettingsError
from ..port.AIAdapter import AIAdapter
from ..port.CredentialRepository import CredentialRepository
from .AIProviderService import AIProviderService

T = TypeVar("T", bound=BaseModel)


class ProviderAIService:
    def __init__(
        self,
        adapters: dict[AIProvider, AIAdapter],
        provider_service: AIProviderService,
        credential_repository: CredentialRepository,
    ) -> None:
        self._adapters = adapters
        self._provider_service = provider_service
        self._credential_repository = credential_repository
        self._model_provider: AIProvider | None = None
        self._model_ids: set[str] = set()

    def _selected_provider(self) -> AIProvider:
        statuses = {}
        for provider in AIProvider:
            try:
                statuses[provider] = bool(self._credential_repository.get_api_key(
                    CredentialType(provider.value)
                ))
            except CredentialStoreError:
                statuses[provider] = None
        try:
            provider = self._provider_service.get_provider(statuses)
        except AIProviderSettingsError as exc:
            raise AIServiceError(AIFailureReason.UNEXPECTED) from exc
        if statuses[provider] is None:
            raise AIServiceError(AIFailureReason.CREDENTIAL_STORE)
        if all(status is False for status in statuses.values()):
            raise NoAIKeysError()
        if not statuses[provider]:
            raise AIServiceError(AIFailureReason.MISSING_API_KEY)
        return provider

    def get_available_models(self) -> list[AIModel]:
        self._model_provider = None
        self._model_ids.clear()
        provider = self._selected_provider()
        models = self._adapters[provider].get_available_models()
        self._model_provider = provider
        self._model_ids = {model.id for model in models}
        return models

    def run_ai(self, prompt: str, model_id: str, output_schema: type[T]) -> T:
        provider = self._selected_provider()
        if provider != self._model_provider or model_id not in self._model_ids:
            raise AIServiceError(AIFailureReason.NO_COMPATIBLE_MODELS)
        return self._adapters[provider].run_ai(prompt, model_id, output_schema)
