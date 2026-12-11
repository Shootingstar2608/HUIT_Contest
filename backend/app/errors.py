"""Lỗi API có mã cụ thể để frontend hướng dẫn người dùng sửa."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

FIELD_NAMES = {"text": "nội dung", "speaker": "vai người nói", "title": "tên phiên", "value": "giá trị",
               "available_at_turn": "lượt khả dụng", "messages": "danh sách tin nhắn", "method": "phương pháp"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, field: str | None = None):
        self.status, self.code, self.message, self.field = status, code, message, field


def not_found(what: str) -> ApiError:
    return ApiError(404, "not_found", f"Không tìm thấy {what}.")


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError):
        return JSONResponse({"detail": {"code": exc.code, "message": exc.message, "field": exc.field}},
                            status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        problems = []
        first_field = None
        for err in exc.errors():
            loc = [str(p) for p in err.get("loc", []) if p != "body"]
            field = loc[-1] if loc else None
            first_field = first_field or field
            where = " › ".join(f"tin {int(p) + 1}" if p.isdigit() else FIELD_NAMES.get(p, p) for p in loc)
            msg = {
                "missing": "bị thiếu",
                "string_too_short": "không được để trống",
                "string_too_long": f"quá dài (tối đa {err.get('ctx', {}).get('max_length')} ký tự)",
                "literal_error": "không hợp lệ",
                "too_long": f"quá nhiều phần tử (tối đa {err.get('ctx', {}).get('max_length')})",
                "json_invalid": "JSON không đúng cấu trúc",
            }.get(err.get("type", ""), err.get("msg", "không hợp lệ"))
            problems.append(f"{where}: {msg}" if where else msg)
        return JSONResponse({"detail": {"code": "invalid_input", "message": "; ".join(problems),
                                         "field": first_field}}, status_code=422)
