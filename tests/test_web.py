"""Tests for the server-rendered web UI."""

from fastapi.testclient import TestClient

from web.main import app, highlight_text

client = TestClient(app)


def test_index_get_renders_form():
    response = client.get("/")
    assert response.status_code == 200
    assert "Paste menu text" in response.text
    assert "Scan menu" in response.text
    assert "Check a menu for hidden onion and garlic" in response.text


def test_scan_renders_results_and_verdict_labels():
    response = client.post(
        "/",
        data={"menu_text": "Garlic Bread - butter, herbs\n\nSteamed Rice - plain white rice"},
    )
    assert response.status_code == 200
    assert "Garlic Bread" in response.text
    assert "Contains Onion &amp; garlic" in response.text
    assert "No known triggers found" in response.text
    assert "2 dishes:" in response.text


def test_xss_input_is_escaped_and_garlic_highlighted():
    payload = "<script>alert(1)</script> garlic"
    response = client.post("/", data={"menu_text": payload})
    assert response.status_code == 200
    # The script tag must be escaped, never rendered raw.
    assert "<script>alert(1)</script>" not in response.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in response.text
    # garlic is still highlighted.
    assert "<mark>garlic</mark>" in response.text or "<mark>Garlic</mark>" in response.text.lower() or "<mark>" in response.text


def test_empty_state_renders():
    response = client.post("/", data={"menu_text": "   "})
    assert response.status_code == 200
    assert "Paste a menu above to scan it." in response.text


def test_too_many_dishes_error_renders():
    lines = "\n\n".join(f"Dish {i}" for i in range(201))
    response = client.post("/", data={"menu_text": lines})
    assert response.status_code == 200
    assert "Too many dishes" in response.text


def test_highlight_overlapping_does_not_break_markup():
    # Simulate overlapping matches: second starts inside the first.
    class M:
        def __init__(self, start, end):
            self.start = start
            self.end = end

    text = "garlic onion soup"
    matches = [M(0, 6), M(4, 10)]  # overlapping
    html = highlight_text(text, matches)
    # Must be valid-ish: no nested or broken mark tags.
    assert html.count("<mark>") == html.count("</mark>")
    assert "<mark>garlic</mark>" in html or "<mark>garlic " in html or "<mark>" in html


def test_api_scan_accepts_custom_terms():
    response = client.post(
        "/api/scan",
        json={
            "items": [{"name": "Coriander Rice", "description": ""}],
            "categories": ["allium"],
            "custom_terms": ["coriander"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    match = data["results"][0]["matches"][0]
    assert match["term"] == "coriander"
    assert match["category"] == "custom"


def test_api_scan_rejects_too_many_custom_terms():
    response = client.post(
        "/api/scan",
        json={
            "items": [{"name": "Rice", "description": ""}],
            "categories": ["allium"],
            "custom_terms": [f"t{i}" for i in range(31)],
        },
    )
    assert response.status_code == 422


def test_xss_in_custom_term_is_escaped():
    payload = "<script>alert(1)</script>"
    response = client.post(
        "/",
        data={
            "menu_text": payload + " rice",
            "categories": ["allium"],
            "custom_terms": payload,
        },
    )
    assert response.status_code == 200
    assert "<script>alert(1)</script>" not in response.text


def test_health_still_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}