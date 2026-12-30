class AIProviderSettingsError(Exception):
    """The AI provider preference could not be read or saved."""


class ImageProviderSettingsError(Exception):
    """The image provider preference could not be read or saved."""


class LanguageSettingsError(Exception):
    """The source language preference could not be read or saved."""
