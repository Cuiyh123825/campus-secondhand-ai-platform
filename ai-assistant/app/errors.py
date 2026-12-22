from __future__ import annotations


class ApiError(Exception):
    """Business error that is rendered with the unified API envelope."""

    def __init__(
        self,
        code: int,
        message: str,
        http_status: int = 400,
        data: object | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
        self.data = data
        self.headers = headers or {}


class DatabaseUnavailable(Exception):
    """Raised when MySQL cannot be reached or a query fails."""


def envelope(code: int, message: str, data: object | None = None) -> dict:
    return {"code": code, "message": message, "data": data}
