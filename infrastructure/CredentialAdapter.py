import keyring
from ..application.exceptions.credential_exceptions import CredentialStoreError
from ..application.credentials.CredentialType import CredentialType

class CredentialAdapter:
    SERVICE_NAME = "ankiweb_cards"

    @staticmethod
    def _accounts(provider: CredentialType) -> tuple[str, ...]:
        if provider == CredentialType.GEMINI:
            # Older versions used these names before CredentialType was introduced.
            return (provider.value, "GEMINI_API_KEY", "api_key")
        return (provider.value,)

    def get_api_key(self, api_key_name: CredentialType) -> str | None:
        try:
            for account in self._accounts(api_key_name):
                key = keyring.get_password(self.SERVICE_NAME, account)
                if key and key.strip():
                    return key.strip()
        except Exception:
            raise CredentialStoreError(
                f"Could not read the {api_key_name.value.title()} key. "
                "Check access to your system credential store."
            ) from None
        return None

    def save_api_key(self, api_key_name: CredentialType, api_key: str) -> None:
        try:
            keyring.set_password(self.SERVICE_NAME, api_key_name.value, api_key)
            if keyring.get_password(self.SERVICE_NAME, api_key_name.value) != api_key:
                raise ValueError("Key verification failed")
        except Exception:
            raise CredentialStoreError(
                f"Could not save and verify the {api_key_name.value.title()} key. "
                "Check access to your system credential store."
            ) from None

    def delete_api_key(self, api_key_name: CredentialType) -> None:
        for account in self._accounts(api_key_name):
            try:
                if keyring.get_password(self.SERVICE_NAME, account) is not None:
                    keyring.delete_password(self.SERVICE_NAME, account)
            except Exception:
                raise CredentialStoreError(
                    f"Could not remove the {api_key_name.value.title()} key."
                ) from None
