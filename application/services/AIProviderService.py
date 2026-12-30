from collections.abc import Callable

from ..dto.AIProvider import AIProvider
from ..exceptions.settings_exceptions import AIProviderSettingsError


class AIProviderService:
    CONFIG_KEY = "ai_provider"

    def __init__(
        self,
        read_config: Callable[[], dict | None],
        write_config: Callable[[dict], None],
    ) -> None:
        self._read_config = read_config
        self._write_config = write_config

    @staticmethod
    def default_provider(
        statuses: dict[AIProvider, bool | None]
    ) -> AIProvider:
        known = [provider for provider in AIProvider if statuses.get(provider) is True]
        return known[0] if len(known) == 1 else AIProvider.GEMINI

    def get_provider(
        self, statuses: dict[AIProvider, bool | None]
    ) -> AIProvider:
        try:
            config = self._read_config() or {}
            saved = config.get(self.CONFIG_KEY)
        except Exception:
            raise AIProviderSettingsError(
                "Could not read the selected AI provider. Please try again."
            ) from None

        try:
            return AIProvider(saved)
        except (ValueError, TypeError):
            return self.default_provider(statuses)

    def save_provider(self, provider: AIProvider) -> None:
        try:
            config = dict(self._read_config() or {})
            config[self.CONFIG_KEY] = provider.value
            self._write_config(config)
            saved = self._read_config() or {}
            if saved.get(self.CONFIG_KEY) != provider.value:
                raise ValueError("Selection verification failed")
        except Exception:
            raise AIProviderSettingsError(
                "The selected AI provider could not be saved. Please try again."
            ) from None
