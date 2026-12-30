from enum import Enum

class AIFailureReason(Enum):
    MISSING_API_KEY = "No API key is stored for the selected AI provider. Add a key or select another provider in Manage API Keys."
    INVALID_API_KEY = "The AI API key is invalid or incorrectly formatted. Check your API key."
    REQUEST_LIMIT = "The AI request limit has been exceeded. Try again later or select a different model."
    TEMPORARY_PROBLEM = "A temporary technical problem occurred. Try again later."
    INVALID_RESPONSE = "The AI service returned an invalid response. Please try again."
    ACCESS_DENIED = "Access to the AI service was denied. Check your API permissions."
    CREDENTIAL_STORE = "The stored AI API key could not be accessed. Check Credential Manager."
    NO_COMPATIBLE_MODELS = "No compatible AI models are available."
    CONNECTION_ERROR = "Check your internet connection and try again."
    UNEXPECTED = "An unexpected error occurred. Please try again."
    
class AIServiceError(Exception):
    def __init__(self, reason: AIFailureReason = AIFailureReason.UNEXPECTED) -> None:
        self.reason = reason
        super().__init__(reason.value)


class NoAIKeysError(AIServiceError):
    """Both AI keys are known to be absent; the panel can show setup."""

    def __init__(self) -> None:
        super().__init__(AIFailureReason.MISSING_API_KEY)
