"""Failures a caller can act on, whether it is the web interface or an MCP client."""


class ServiceError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message
