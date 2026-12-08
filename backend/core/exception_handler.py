# Exception handlers for general api use
from fastapi import Request
from fastapi.responses import JSONResponse
import logging


logger = logging.getLogger('api')


class APIError(Exception):
    status_code = 500

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class TaxonNotFoundError(APIError):
    status_code = 404


class InvalidTaxonRankError(APIError):
    status_code = 400


async def api_error_handler(request: Request, exc: Exception):
    assert isinstance(exc, APIError)
    return JSONResponse(status_code=exc.status_code, content={'detail': exc.detail})


async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception on %s %s",
                 request.method, request.url.path, exc_info=exc)
    return JSONResponse(status_code=500, content={'detail': 'Internal server error'})
