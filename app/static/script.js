const form = document.getElementById("audit-form");
const urlInput = document.getElementById("url-input");
const auditButton = document.getElementById("audit-button");

const results = document.getElementById("results");
const errorMessage = document.getElementById("error-message");


form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const url = urlInput.value.trim();

    hideError();
    results.hidden = true;

    auditButton.disabled = true;
    auditButton.textContent = "Auditing...";

    try {
        const response = await fetch("/api/audit", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                url: url
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(getErrorMessage(data));
        }

        displayResults(data);

    } catch (error) {
        showError(
            error.message || "Something went wrong while auditing the page."
        );

    } finally {
        auditButton.disabled = false;
        auditButton.textContent = "Audit Page";
    }
});


function displayResults(data) {
    document.getElementById("result-url").textContent =
        data.url;

    document.getElementById("status-code").textContent =
        data.status_code;

    document.getElementById("response-time").textContent =
        `${data.response_time_ms} ms`;

    document.getElementById("page-title").textContent =
        data.title || "Not provided";

    document.getElementById("meta-description").textContent =
        data.meta_description || "Not provided";

    document.getElementById("h1-count").textContent =
        data.h1_count;

    document.getElementById("word-count").textContent =
        data.word_count;

    document.getElementById("total-images").textContent =
        data.images.total;

    document.getElementById("missing-alt").textContent =
        data.images.missing_alt;

    results.hidden = false;
}


function getErrorMessage(data) {
    if (
        data.detail &&
        typeof data.detail === "object" &&
        !Array.isArray(data.detail) &&
        data.detail.message
    ) {
        return data.detail.message;
    }

    if (Array.isArray(data.detail) && data.detail.length > 0) {
        return data.detail[0].msg || "The URL is invalid.";
    }

    return "Page Pulse could not audit this URL.";
}


function showError(message) {
    errorMessage.textContent = message;
    errorMessage.hidden = false;
}


function hideError() {
    errorMessage.textContent = "";
    errorMessage.hidden = true;
}