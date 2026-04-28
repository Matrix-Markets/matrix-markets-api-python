from __future__ import annotations

from typing import Any


class MatrixApiError(Exception):
    """Error returned by the Matrix Markets API."""

    def __init__(
        self,
        message: str,
        status: int,
        code: str | None = None,
        response: Any = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.response = response

    def __repr__(self) -> str:
        if self.code:
            return f"MatrixApiError({self.status} [{self.code}]: {self})"
        return f"MatrixApiError({self.status}: {self})"
