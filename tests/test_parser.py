from app.parser import parse_page


def test_parse_page_happy_path():
    html = """
    <!DOCTYPE html>
    <html>
        <head>
            <title>Page Pulse Test</title>
            <meta
                name="description"
                content="A test page for Page Pulse."
            >
        </head>

        <body>
            <h1>Main Heading</h1>

            <p>Hello world from Page Pulse.</p>

            <img src="logo.png" alt="Company logo">
            <img src="photo.jpg">
        </body>
    </html>
    """

    result = parse_page(html)

    assert result["title"] == "Page Pulse Test"
    assert result["meta_description"] == "A test page for Page Pulse."
    assert result["h1_count"] == 1

    assert result["images"]["total"] == 2
    assert result["images"]["missing_alt"] == 1

    assert result["word_count"] > 0


def test_parse_page_handles_missing_metadata():
    html = """
    <html>
        <head></head>

        <body>
            <p>This page has no title or meta description.</p>
        </body>
    </html>
    """

    result = parse_page(html)

    assert result["title"] is None
    assert result["meta_description"] is None
    assert result["h1_count"] == 0

    assert result["images"]["total"] == 0
    assert result["images"]["missing_alt"] == 0

def test_parse_page_detects_missing_image_alt_text():
    html = """
    <html>
        <body>
            <img src="one.jpg" alt="Valid description">
            <img src="two.jpg">
            <img src="three.jpg" alt="">
        </body>
    </html>
    """

    result = parse_page(html)

    assert result["images"]["total"] == 3
    assert result["images"]["missing_alt"] == 2

def test_parse_page_excludes_non_visible_content_from_word_count():
    html = """
    <html>
        <head>
            <style>
                body background hidden words
            </style>

            <script>
                const hiddenWords = "these should not count";
            </script>
        </head>

        <body>
            <p>These words should count.</p>
        </body>
    </html>
    """

    result = parse_page(html)

    assert result["word_count"] == 4