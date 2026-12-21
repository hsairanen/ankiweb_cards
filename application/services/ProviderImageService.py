from ..credentials.CredentialType import CredentialType
from ..dto.ImageProvider import ImageProvider
from ..exceptions.credential_exceptions import CredentialStoreError
from ..port.CredentialRepository import CredentialRepository
from ..port.ImageAdapter import ImageAdapter
from .ImageProviderService import ImageProviderService
from .ImageService import ImageService


class ProviderImageService(ImageService):
    def __init__(
        self,
        adapters: dict[ImageProvider, ImageAdapter],
        provider_service: ImageProviderService,
        credential_repository: CredentialRepository,
    ) -> None:
        self._adapters = adapters
        self._provider_service = provider_service
        self._credential_repository = credential_repository

    def _key_status(self, credential_type: CredentialType) -> bool | None:
        try:
            return bool(self._credential_repository.get_api_key(credential_type))
        except CredentialStoreError:
            return None

    def fetch_image(self, word: str) -> bytes | None:
        provider = self._provider_service.get_provider(
            self._key_status(CredentialType.PIXABAY),
            self._key_status(CredentialType.PEXELS),
        )
        return self._adapters[provider].fetch_image(word)
