from collections.abc import Callable

from ..dto.ImageProvider import ImageProvider
from ..exceptions.settings_exceptions import ImageProviderSettingsError


class ImageProviderService:
    CONFIG_KEY = "image_provider"

    def __init__(
        self,
        read_config: Callable[[], dict | None],
        write_config: Callable[[dict], None],
    ) -> None:
        self._read_config = read_config
        self._write_config = write_config

    @staticmethod
    def default_provider(pixabay: bool | None, pexels: bool | None) -> ImageProvider:
        if pexels is True and pixabay is not True:
            return ImageProvider.PEXELS
        return ImageProvider.PIXABAY

    def get_provider(self, pixabay: bool | None, pexels: bool | None) -> ImageProvider:
        try:
            config = self._read_config() or {}
            saved = config.get(self.CONFIG_KEY)
        except Exception:
            raise ImageProviderSettingsError(
                "Could not read the selected image provider. Please try again."
            ) from None

        try:
            return ImageProvider(saved)
        except (ValueError, TypeError):
            return self.default_provider(pixabay, pexels)

    def save_provider(self, provider: ImageProvider) -> None:
        try:
            config = dict(self._read_config() or {})
            config[self.CONFIG_KEY] = provider.value
            self._write_config(config)
            saved = self._read_config() or {}
            if saved.get(self.CONFIG_KEY) != provider.value:
                raise ValueError("Selection verification failed")
        except Exception:
            raise ImageProviderSettingsError(
                "The selected image provider could not be saved. Please try again."
            ) from None
