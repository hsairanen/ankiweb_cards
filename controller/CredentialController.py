from .request.SaveApiKeyRequest import SaveApiKeyRequest
from ..application.credentials.CredentialType import CredentialType
from ..application.services.CredentialService import CredentialService

class CredentialController:
    def __init__(self, credential_service: CredentialService):
        self.credential_service = credential_service
    
    def has_api_key(self, credential_type: CredentialType) -> bool:
        return bool(self.credential_service.get_api_key(credential_type))

    def on_save_clicked(self, request: SaveApiKeyRequest):
        
        return self.credential_service.set_api_key(request=request)
