"""Domain errors and their HTTP mapping."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str, code: str = "error"):
        super().__init__(message)
        self.message = message
        self.code = code


class InvalidFen(AppError):
    status_code = 422

    def __init__(self, message: str):
        super().__init__(message, "invalid_fen")


class InvalidMove(AppError):
    status_code = 422

    def __init__(self, message: str):
        super().__init__(message, "invalid_move")


class NotFound(AppError):
    status_code = 404

    def __init__(self, message: str):
        super().__init__(message, "not_found")


class EngineUnavailable(AppError):
    status_code = 503

    def __init__(self, message: str):
        super().__init__(message, "stockfish_unavailable")


class NeuralUnavailable(AppError):
    status_code = 503

    def __init__(self, message: str):
        super().__init__(message, "neural_unavailable")


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message, "code": exc.code})
