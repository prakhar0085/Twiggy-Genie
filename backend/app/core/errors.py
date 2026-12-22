class DomainError(Exception):
    """A business-rule failure with a stable code that clients can act on."""

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
