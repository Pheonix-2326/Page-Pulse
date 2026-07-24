from pathlib import Path

from fastapi import FastAPI, HTTPException

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.fetcher import (
    FetchConnectionError,
    FetchTimeoutError,
    NonHTMLResponseError,
    ResponseTooLargeError,
    TooManyRedirectsError,
    UnsafeURLError,
    fetch_page,
)
from app.models import AuditRequest, AuditResponse, ErrorResponse
from app.parser import parse_page


app = FastAPI(
    title="Page Pulse API",
    description="API for auditing basic information about a web page.",
    version="1.0.0",
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.post(
    "/api/audit",
    response_model=AuditResponse,
    summary="Audit a webpage",
    description=(
        "Fetches a public HTTP or HTTPS webpage and returns basic "
        "metadata, structure, image accessibility information, "
        "response time, and approximate word count."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": "The URL points to an unsafe or private destination.",
        },
        413: {
            "model": ErrorResponse,
            "description": "The webpage response is too large to audit.",
        },
        422: {
            "description": "Invalid input or the resource is not an HTML webpage.",
        },
        502: {
            "model": ErrorResponse,
            "description": "Page Pulse could not connect to the destination.",
        },
        504: {
            "model": ErrorResponse,
            "description": "The destination did not respond within the timeout.",
        },
        508: {
            "model": ErrorResponse,
            "description": "The destination exceeded the redirect limit.",
        },
    },
)


def audit_page(request: AuditRequest):
    try:
        fetched = fetch_page(str(request.url))

        parsed = parse_page(fetched["html"])

        return {
            "url": fetched["url"],
            "status_code": fetched["status_code"],
            "response_time_ms": fetched["response_time_ms"],
            **parsed,
        }

    except UnsafeURLError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "UNSAFE_URL",
                "message": str(exc),
            },
        ) from exc

    except FetchTimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail={
                "code": "REQUEST_TIMEOUT",
                "message": str(exc),
            },
        ) from exc

    except FetchConnectionError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "CONNECTION_ERROR",
                "message": str(exc),
            },
        ) from exc

    except NonHTMLResponseError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "NON_HTML_RESPONSE",
                "message": str(exc),
            },
        ) from exc

    except ResponseTooLargeError as exc:
        raise HTTPException(
            status_code=413,
            detail={
                "code": "RESPONSE_TOO_LARGE",
                "message": str(exc),
            },
        ) from exc

    except TooManyRedirectsError as exc:
        raise HTTPException(
            status_code=508,
            detail={
                "code": "TOO_MANY_REDIRECTS",
                "message": str(exc),
            },
        ) from exc