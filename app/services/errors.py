class BackendUnavailable(RuntimeError):
    """An external service required to complete the request is unavailable."""


class DocumentProcessingError(ValueError):
    """An uploaded document cannot be read or processed."""


class ModelResponseError(RuntimeError):
    """The configured language model returned unusable structured data."""
