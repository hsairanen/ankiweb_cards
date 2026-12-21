from .request.SaveApiKeyRequest import SaveApiKeyRequest
from ..application.credentials.CredentialType import CredentialType
from ..application.services.CredentialService import CredentialService
from ..application.dto.ImageProvider import ImageProvider
from ..application.services.ImageProviderService import ImageProviderService

class CredentialController:
    def __init__(
        self,
        credential_service: CredentialService,
        image_provider_service: ImageProviderService,
    ) -> None:
        self.credential_service = credential_service
        self.image_provider_service = image_provider_service
    
    def has_api_key(self, credential_type: CredentialType) -> bool:
        return bool(self.credential_service.get_api_key(credential_type))

    def on_save_clicked(self, request: SaveApiKeyRequest) -> None:
        
        return self.credential_service.set_api_key(request=request)

    def get_image_provider(self, pixabay: bool | None, pexels: bool | None) -> ImageProvider:
        return self.image_provider_service.get_provider(pixabay, pexels)

    def save_image_provider(self, provider: ImageProvider) -> None:
        self.image_provider_service.save_provider(provider)
