import ipaddress
import socket
import time

import httpx


REQUEST_TIMEOUT = 10.0
MAX_RESPONSE_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_REDIRECTS = 5


class FetchError(Exception):
    """Base exception for webpage fetching errors."""


class TooManyRedirectsError(FetchError):
    pass


class UnsafeURLError(FetchError):
    pass


class FetchTimeoutError(FetchError):
    pass


class FetchConnectionError(FetchError):
    pass


class NonHTMLResponseError(FetchError):
    pass


class ResponseTooLargeError(FetchError):
    pass


def validate_hostname(hostname: str) -> None:
    """
    Reject localhost and hostnames that resolve to non-public IP addresses.
    """

    if not hostname:
        raise UnsafeURLError("URL does not contain a valid hostname.")

    if hostname.lower() == "localhost":
        raise UnsafeURLError("Localhost URLs are not allowed.")

    try:
        addresses = socket.getaddrinfo(
            hostname,
            None,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        raise FetchConnectionError(
            "The website hostname could not be resolved."
        ) from exc

    for address in addresses:
        ip_string = address[4][0]

        try:
            ip = ipaddress.ip_address(ip_string)
        except ValueError:
            continue

        if not ip.is_global:
            raise UnsafeURLError(
                "URLs pointing to private or internal networks are not allowed."
            )


def validate_url(url: str) -> None:
    """
    Validate the URL scheme and destination before requesting it.
    """

    try:
        parsed_url = httpx.URL(url)
    except Exception as exc:
        raise UnsafeURLError("The provided URL is invalid.") from exc

    if parsed_url.scheme not in ("http", "https"):
        raise UnsafeURLError(
            "Only HTTP and HTTPS URLs are allowed."
        )

    validate_hostname(parsed_url.host)


def fetch_page(url: str) -> dict:
    """
    Safely fetch an HTML webpage and return its response information.

    Redirects are followed manually so every new destination can be
    validated before Page Pulse connects to it.
    """

    current_url = url
    start_time = time.perf_counter()

    try:
        with httpx.Client(
            timeout=REQUEST_TIMEOUT,
            follow_redirects=False,
            headers={
                "User-Agent": "PagePulse/1.0"
            },
        ) as client:

            for _ in range(MAX_REDIRECTS + 1):
                validate_url(current_url)

                response = client.get(current_url)

                if response.is_redirect:
                    location = response.headers.get("location")

                    if not location:
                        raise FetchConnectionError(
                            "The website returned a redirect without a destination."
                        )

                    current_url = str(
                        response.url.join(location)
                    )

                    continue

                break

            else:
                raise TooManyRedirectsError(
                    "The website redirected too many times."
                )

    except httpx.TimeoutException as exc:
        raise FetchTimeoutError(
            "The website took too long to respond."
        ) from exc

    except httpx.RequestError as exc:
        raise FetchConnectionError(
            "Page Pulse could not connect to the website."
        ) from exc

    response_time_ms = round(
        (time.perf_counter() - start_time) * 1000
    )

    content_type = response.headers.get(
        "content-type",
        "",
    ).lower()

    if "text/html" not in content_type:
        raise NonHTMLResponseError(
            "The URL did not return an HTML webpage."
        )

    if len(response.content) > MAX_RESPONSE_SIZE:
        raise ResponseTooLargeError(
            "The webpage is too large to audit."
        )

    return {
        "url": str(response.url),
        "status_code": response.status_code,
        "response_time_ms": response_time_ms,
        "html": response.text,
    }