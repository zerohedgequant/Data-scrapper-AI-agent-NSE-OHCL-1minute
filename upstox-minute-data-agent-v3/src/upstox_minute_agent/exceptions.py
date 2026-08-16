class AgentError(Exception): pass
class AuthenticationError(AgentError): pass
class RateLimitError(AgentError):
    def __init__(self, message, retry_after=None):
        super().__init__(message); self.retry_after = retry_after
class TransientAPIError(AgentError): pass
class PermanentAPIError(AgentError): pass
class DataValidationError(AgentError): pass
