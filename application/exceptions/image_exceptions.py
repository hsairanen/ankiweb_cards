from enum import Enum


class ImageFailureReason(Enum):
    MISSING_API_KEY = "No image was attached to the flashcard because no API key is stored."
    INVALID_API_KEY = "No image was attached to the flashcard because the API key is invalid or incorrectly formatted."
    REQUEST_LIMIT = "No image was attached to the flashcard because the request limit has been exceeded. Try again later."
    TEMPORARY_PROBLEM = "No image was attached to the flashcard because of temporary technical problems. Try again later."
    NO_MATCH = "No image was attached to the flashcard because no matching image was found."
    ACCESS_DENIED = "No image was attached to the flashcard because access to the image bank was denied. Check your API permissions."
    CREDENTIAL_STORE = "No image was attached to the flashcard because the stored API key could not be accessed. Check Windows Credential Manager."
    UNEXPECTED = "No image was attached to the flashcard because of an unexpected error."


class ImageServiceError(Exception):
    def __init__(self, reason: ImageFailureReason = ImageFailureReason.UNEXPECTED) -> None:
        self.reason = reason
        super().__init__(reason.value)
