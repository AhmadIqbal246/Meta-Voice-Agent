class AIServiceError(Exception):
    """Raised by AI services. ``code`` is a short machine-readable reason."""

    def __init__(self, message, code="ai_error"):
        super().__init__(message)
        self.code = code


class AIConfigurationError(AIServiceError):
    """A required key or setting for an AI provider is missing."""

    def __init__(self, message):
        super().__init__(message, code="ai_not_configured")
