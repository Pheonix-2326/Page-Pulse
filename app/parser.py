from bs4 import BeautifulSoup


def parse_page(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    # Page title
    title = None
    if soup.title and soup.title.string:
        title = soup.title.string.strip()

    # Meta description
    meta_description = None
    description_tag = soup.find("meta", attrs={"name": "description"})

    if description_tag:
        content = description_tag.get("content")
        if content:
            meta_description = content.strip()

    # H1 count
    h1_count = len(soup.find_all("h1"))

    # Image statistics
    images = soup.find_all("img")
    total_images = len(images)

    missing_alt = sum(
        1
        for image in images
        if not image.get("alt", "").strip()
    )

    # Approximate visible word count
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    word_count = len(text.split())

    return {
        "title": title,
        "meta_description": meta_description,
        "h1_count": h1_count,
        "images": {
            "total": total_images,
            "missing_alt": missing_alt,
        },
        "word_count": word_count,
    }