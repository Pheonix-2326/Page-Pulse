from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)

def test_audit_endpoint_success(monkeypatch):
    def fake_fetch_page(url):
        return {
            "url": "https://example.com/",
            "status_code": 200,
            "response_time_ms": 120,
            "html": """
                <html>
                    <head>
                        <title>Example Test</title>
                        <meta
                            name="description"
                            content="Test description"
                        >
                    </head>

                    <body>
                        <h1>Hello</h1>
                        <p>This is a test page.</p>
                        <img src="image.jpg">
                    </body>
                </html>
            """,
        }

    monkeypatch.setattr(
        "app.main.fetch_page",
        fake_fetch_page,
    )

    response = client.post(
        "/api/audit",
        json={
            "url": "https://example.com"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["url"] == "https://example.com/"
    assert data["status_code"] == 200
    assert data["response_time_ms"] == 120
    assert data["title"] == "Example Test"
    assert data["meta_description"] == "Test description"
    assert data["h1_count"] == 1
    assert data["images"]["total"] == 1
    assert data["images"]["missing_alt"] == 1


def test_audit_endpoint_rejects_invalid_url():
    response = client.post(
        "/api/audit",
        json={
            "url": "not-a-valid-url"
        },
    )

    assert response.status_code == 422


def test_audit_endpoint_handles_unsafe_url(monkeypatch):
    from app.fetcher import UnsafeURLError

    def fake_fetch_page(url):
        raise UnsafeURLError(
            "URLs pointing to private or internal networks are not allowed."
        )

    monkeypatch.setattr(
        "app.main.fetch_page",
        fake_fetch_page,
    )

    response = client.post(
        "/api/audit",
        json={
            "url": "http://127.0.0.1"
        },
    )

    assert response.status_code == 400

    data = response.json()

    assert data["detail"]["code"] == "UNSAFE_URL"


def test_audit_endpoint_handles_non_html_response(monkeypatch):
    from app.fetcher import NonHTMLResponseError

    def fake_fetch_page(url):
        raise NonHTMLResponseError(
            "The URL did not return an HTML webpage."
        )

    monkeypatch.setattr(
        "app.main.fetch_page",
        fake_fetch_page,
    )

    response = client.post(
        "/api/audit",
        json={
            "url": "https://example.com/image.png"
        },
    )

    assert response.status_code == 422

    data = response.json()

    assert data["detail"]["code"] == "NON_HTML_RESPONSE"