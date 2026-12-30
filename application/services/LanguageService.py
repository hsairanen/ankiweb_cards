from collections.abc import Callable

from ..exceptions.settings_exceptions import LanguageSettingsError


SUPPORTED_LANGUAGES = (
    "Dutch", "Estonian", "Finnish", "French", "German", "Italian",
    "Norwegian", "Polish", "Portuguese", "Spanish", "Swedish",
)
DEFAULT_LANGUAGE = "Spanish"


class LanguageService:
    CONFIG_KEY = "source_language"

    def __init__(
        self,
        read_config: Callable[[], dict | None],
        write_config: Callable[[dict], None],
    ) -> None:
        self._read_config = read_config
        self._write_config = write_config

    def get_language(self) -> str:
        try:
            saved = (self._read_config() or {}).get(self.CONFIG_KEY)
        except Exception:
            raise LanguageSettingsError(
                "Could not read the selected language. Spanish is selected. Please try again."
            ) from None
        return saved if saved in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE

    def save_language(self, language: str) -> None:
        try:
            if language not in SUPPORTED_LANGUAGES:
                raise ValueError("Unsupported language")
            config = dict(self._read_config() or {})
            config[self.CONFIG_KEY] = language
            self._write_config(config)
            if (self._read_config() or {}).get(self.CONFIG_KEY) != language:
                raise ValueError("Selection verification failed")
        except Exception:
            raise LanguageSettingsError(
                "The selected language could not be saved. Please try again."
            ) from None
