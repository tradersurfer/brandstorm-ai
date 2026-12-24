import json
from unittest import mock

from brandstorm.clearance import apps
from brandstorm import check


def res(*names):
    return json.dumps({"resultCount": len(names), "results": [
        {"trackName": n, "sellerName": "Seller", "trackViewUrl": "https://apps.apple.com/us/app/x/id1"} for n in names]}).encode()


def test_exact_app_name_with_tagline_is_taken():
    with mock.patch.object(apps, "http_get", lambda *a, **k: (200, res("Calm: Sleep & Meditation", "Calmer"), "")):
        out = apps.check_apps("Calm")
    assert out["apple"]["status"] == "taken"
    assert out["apple"]["matches"][0]["name"].startswith("Calm:")
    assert out["google_play"]["status"] == "unknown"


def test_no_exact_match_is_open_for_apple_only():
    with mock.patch.object(apps, "http_get", lambda *a, **k: (200, res("Calmer Days", "Calm Kids"), "")):
        assert apps.check_apps("Calm")["apple"]["status"] == "open"


def test_errors_are_unknown_never_open():
    with mock.patch.object(apps, "http_get", lambda *a, **k: (None, b"", "TimeoutError")):
        assert apps.check_apps("Calm")["apple"]["status"] == "unknown"
    with mock.patch.object(apps, "http_get", lambda *a, **k: (200, b"<html>", "")):
        assert apps.check_apps("Calm")["apple"]["status"] == "unknown"
    with mock.patch.object(apps, "http_get", lambda *a, **k: (403, b"", "")):
        assert apps.check_apps("Calm")["apple"]["status"] == "unknown"


def test_untrusted_app_link_dropped():
    r = apps.classify("Calm", [{"trackName": "Calm", "trackViewUrl": "https://evil.example/x"}])
    assert r["matches"][0]["url"] is None


def test_app_match_moves_verdict_to_caution():
    result = {"name": "Calm", "uspto": {}, "domain": {}, "state": {}, "social": {},
              "apps": {"apple": {"status": "taken", "matches": [{"name": "Calm", "seller": "Calm.com"}]}}}
    level, reasons = check.verdict(result)
    assert level == check.CAUTION and any("App Store" in r for r in reasons)
