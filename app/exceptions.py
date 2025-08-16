"""
RFC 7807 Problem Details準拠の例外処理
"""
from fastapi import Request
from fastapi.responses import JSONResponse


class ProblemDetailException(Exception):
    """RFC 7807 Problem Details準拠の例外クラス"""
    
    def __init__(
        self,
        status_code: int,
        detail: str,
        title: str = None,
        type_: str = None,
        instance: str = None,
        errors: dict = None
    ):
        self.status_code = status_code
        self.detail = detail
        self.title = title or self._get_default_title(status_code)
        self.type = type_ or f"/errors/{self._get_error_type(status_code)}"
        self.instance = instance
        self.errors = errors
    
    def _get_default_title(self, status_code: int) -> str:
        """デフォルトタイトル取得"""
        titles = {
            400: "Bad Request",
            401: "Unauthorized", 
            403: "Forbidden",
            404: "Not Found",
            409: "Conflict",
            422: "Validation Error",
            500: "Internal Server Error"
        }
        return titles.get(status_code, "Error")
    
    def _get_error_type(self, status_code: int) -> str:
        """エラータイプ取得"""
        types = {
            400: "bad-request",
            401: "unauthorized",
            403: "forbidden", 
            404: "not-found",
            409: "conflict",
            422: "validation",
            500: "internal-error"
        }
        return types.get(status_code, "error")


async def problem_detail_exception_handler(request: Request, exc: ProblemDetailException):
    """RFC 7807 Problem Details例外ハンドラー"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "type": exc.type,
            "title": exc.title,
            "status": exc.status_code,
            "detail": exc.detail,
            "instance": str(request.url),
            **({"errors": exc.errors} if exc.errors else {})
        }
    )