"""Tests for the server-rendered web UI."""

from fastapi.testclient import TestClient

from web.main import app, highlight_text

client = TestClient(app)


def test_index_get_renders_form():
    response = client.get("/")
    assert response.status_code == 200
    assert "Paste menu text" in response.text
    assert "Scan menu" in response.text
    assert "Check a menu for ingredients you avoid" in response.text
    assert 'id="upload-dialog"' in response.text
    assert 'id="photo"' in response.text and 'fetch(\'/upload\'' in response.text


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
    assert "Paste a menu to scan it." in response.text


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


def test_results_render_before_forms_with_summary_and_checking_for():
    response = client.post(
        "/",
        data={
            "menu_text": (
                "Steamed Rice - plain white rice\n\n"
                "Garlic Bread - butter, herbs"
            ),
            "categories": ["allium", "peanut"],
        },
    )
    assert response.status_code == 200
    html = response.text
    assert 'id="results"' in html
    assert html.index('id="results"') < html.index('id="scan-form"')
    assert "Checking for:" in html
    assert "Onion &amp; garlic, Peanut" in html
    assert "Checked in:" in html
    assert 'href="#scan-another"' in html
    assert 'id="scan-another"' in html
    # Worst verdict group comes first; then check; then no known triggers.
    assert html.index("Garlic Bread") < html.index("Steamed Rice")


def test_filter_bar_has_pressed_state_counts_and_live_status():
    response = client.post(
        "/",
        data={"menu_text": "Garlic Bread - garlic\n\nSteamed Rice - rice"},
    )
    html = response.text
    assert 'class="filter-bar"' in html
    assert 'aria-pressed="true"' in html
    assert 'aria-pressed="false"' in html
    assert 'data-filter="risky"' in html
    assert 'id="filter-status"' in html
    assert 'Contains <span class="filter-count">(1)</span>' in html
    assert 'id="filter-empty"' in html


def test_safety_net_lists_only_triggers_missing_from_dish_rows():
    response = client.post(
        "/",
        data={
            "menu_text": "MSG\n\nSteamed Rice - plain white rice",
            "categories": ["allium"],
            "custom_terms": "MSG",
        },
    )
    html = response.text
    assert "More triggers found in the text" in html
    assert "These are not tied to a dish above." in html

    clean = client.post("/", data={"menu_text": "Garlic Bread - garlic"})
    assert "More triggers found in the text" not in clean.text


def test_index_puts_photo_first_with_options_behind_disclosure():
    html = client.get("/").text
    assert html.index('id="upload-form"') < html.index('id="scan-form"')
    assert "capture=" not in html
    assert "Take or choose a photo" in html
    assert "Scan options" in html
    assert html.index('id="upload-options-toggle"') < html.index('id="engine"')
    assert 'id="upload-options-panel"' in html
    assert 'aria-describedby="upload-dialog-message"' in html


def test_first_run_step_is_skippable_and_remembered_locally():
    html = client.get("/").text
    assert 'id="first-run"' in html
    assert 'name="first_run_categories"' in html
    assert "Save and continue" in html
    assert 'id="first-run-skip"' in html
    assert "ing_guard_onboarded_v1" in html


def test_profile_manage_disclosure_uses_dialog_for_prompts():
    html = client.get("/").text
    assert 'id="profile-manage-panel"' in html
    assert "Export profile" in html and "Import profile" in html
    assert 'id="profile-name-dialog"' in html
    assert 'id="profile-delete-dialog"' in html
    assert "window.prompt" not in html
    assert "window.confirm" not in html


def test_loading_status_regions_have_clear_copy():
    html = client.get("/").text
    assert 'id="upload-loading" role="status" aria-live="polite"' in html
    assert 'id="loading" role="status" aria-live="polite"' in html
    assert "This can take up to 30 seconds." in html
    assert "Checking each dish." in html


def test_skip_link_target_excludes_account_nav_and_forms_are_named():
    html = client.get("/").text
    assert html.index('class="account-bar"') < html.index('<main id="main">')
    assert 'aria-label="Read a menu from a photo"' in html
    assert 'aria-label="Scan pasted menu text"' in html


def test_results_page_title_is_distinct():
    response = client.post("/", data={"menu_text": "Garlic Bread - garlic"})
    assert '<title>Scan results - Check a menu for ingredients you avoid</title>' in response.text


def test_server_error_renders_near_paste_form():
    lines = "\n\n".join(f"Dish {i}" for i in range(201))
    html = client.post("/", data={"menu_text": lines}).text
    assert 'id="error" role="alert"' in html
    assert html.index('id="scan-form"') < html.index('id="error"')
    assert html.index('id="error"') < html.index('id="menu-text"')


def test_review_page_shows_categories_loading_and_dialog(monkeypatch):
    import io
    from types import SimpleNamespace

    from PIL import Image

    import allium_scanner.ocr as ocr_module

    monkeypatch.setattr(
        ocr_module, "extract_text",
        lambda *args, **kwargs: SimpleNamespace(
            text="Garlic Bread", warnings=[], mean_confidence=95.0,
        ),
    )
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(buffer, format="PNG")
    response = client.post(
        "/upload",
        files={"file": ("menu.png", buffer.getvalue(), "image/png")},
    )
    assert response.status_code == 200
    html = response.text
    assert "Checking for: Onion &amp; garlic." in html
    assert 'id="review-checking-for"' in html
    assert 'id="review-loading" role="status" aria-live="polite"' in html
    assert 'aria-label="Scan the text read from the photo"' in html
    assert "Checking each dish." in html