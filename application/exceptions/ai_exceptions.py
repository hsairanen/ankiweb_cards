class AIServiceError(Exception):
    pass

class AIQuotaExceededError(AIServiceError):
    pass

class AIAccessError(AIServiceError):
    pass

class MissingApiKeyError(Exception):
    pass
