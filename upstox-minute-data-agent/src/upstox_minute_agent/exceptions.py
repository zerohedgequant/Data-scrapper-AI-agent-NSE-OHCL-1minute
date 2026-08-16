class AgentError(Exception):
    """Base agent exception."""


class AuthenticationError(AgentError):
    """Access token is missing, expired, or rejected."""


class RateLimitError(AgentError):
    """Upstox rate limit was reached."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class TransientAPIError(AgentError):
    """Temporary HTTP/network/server error that can be retried."""


class PermanentAPIError(AgentError):
    """Request failed in a way that should not be retried."""


class InstrumentNotFound(AgentError):
    """Requested symbol could not be resolved."""


class DataValidationError(AgentError):
    """Returned candles failed integrity validation."""
