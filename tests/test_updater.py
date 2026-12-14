import io
import os
import unittest
from unittest.mock import patch

from updater import (
    download_installer_asset,
    evaluate_release_payload,
    is_allowed_update_url,
    parse_version_tuple,
)


class _FakeResponse(io.BytesIO):
    def __init__(self, data, url, content_length=None):
        super().__init__(data)
        self._url = url
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class UpdaterTests(unittest.TestCase):
    def test_parse_version_tuple(self):
        self.assertEqual(parse_version_tuple("v2.5.0"), (2, 5, 0))
        self.assertGreater(parse_version_tuple("v2.6.0"), parse_version_tuple("2.5.9"))
        self.assertEqual(parse_version_tuple("2.5.1-beta"), (2, 5, 1))

    def test_is_allowed_update_url_validates_https_github_hosts(self):
        self.assertTrue(is_allowed_update_url("https://github.com/Rajkumsr/Soniq-Max/releases"))
        self.assertTrue(is_allowed_update_url("https://objects.githubusercontent.com/pkg/setup.exe"))
        self.assertFalse(is_allowed_update_url("http://github.com/Rajkumsr/Soniq-Max/releases"))
        self.assertFalse(is_allowed_update_url("https://example.com/setup.exe"))

    def test_evaluate_release_payload_detects_new_version_and_same_tag_tweaks(self):
        payload = {
            "tag_name": "v2.5.1",
            "html_url": "https://github.com/Rajkumsr/Soniq-Max/releases/tag/v2.5.1",
            "assets": [
                {
                    "name": "SONIQ_MAX_Setup_v2.5.1.exe",
                    "browser_download_url": "https://github.com/Rajkumsr/Soniq-Max/releases/download/v2.5.1/SONIQ_MAX_Setup_v2.5.1.exe",
                    "size": 27000000,
                    "updated_at": "2026-12-15T10:00:00Z",
                }
            ],
        }
        info = evaluate_release_payload(payload, current_version="2.5.0")
        self.assertEqual(info.status, "update_available")
        self.assertFalse(info.is_same_version_tweak)
        self.assertEqual(info.asset_name, "SONIQ_MAX_Setup_v2.5.1.exe")

        same_tag_payload = {
            "tag_name": "v2.5.0",
            "html_url": "https://github.com/Rajkumsr/Soniq-Max/releases/tag/v2.5.0",
            "assets": [
                {
                    "name": "SONIQ_MAX_Setup_v2.5.0.exe",
                    "browser_download_url": "https://github.com/Rajkumsr/Soniq-Max/releases/download/v2.5.0/SONIQ_MAX_Setup_v2.5.0.exe",
                    "size": 27000000,
                    "updated_at": "2026-12-14T18:00:00Z",
                }
            ],
        }
        # Remote asset uploaded ~6 min after compile -> same build, up to date
        up_to_date = evaluate_release_payload(
            same_tag_payload,
            current_version="2.5.0",
            local_build_ts=1797270840.0,  # 2026-12-14T17:54:00Z
        )
        self.assertEqual(up_to_date.status, "up_to_date")

        # Remote asset uploaded > 1 hour after local build -> newer tweak available
        tweak_avail = evaluate_release_payload(
            same_tag_payload,
            current_version="2.5.0",
            local_build_ts=1797264000.0,  # 2026-12-14T16:00:00Z
        )
        self.assertEqual(tweak_avail.status, "update_available")
        self.assertTrue(tweak_avail.is_same_version_tweak)

    def test_download_installer_asset_validates_pe_header_and_size(self):
        valid_exe = b"MZ" + (b"\x00" * 2046)
        resp = _FakeResponse(
            valid_exe,
            "https://objects.githubusercontent.com/releases/SONIQ_MAX_Setup_test.exe",
            content_length=len(valid_exe),
        )
        with patch("updater.urllib.request.urlopen", return_value=resp):
            path = download_installer_asset(
                "https://github.com/Rajkumsr/Soniq-Max/releases/download/v2.5.0/SONIQ_MAX_Setup_test.exe",
                asset_name="SONIQ_MAX_Setup_test.exe",
                expected_size=len(valid_exe),
            )
            try:
                self.assertTrue(os.path.isfile(path))
                self.assertEqual(os.path.getsize(path), len(valid_exe))
            finally:
                if os.path.isfile(path):
                    os.unlink(path)

        bad_header = _FakeResponse(
            b"<html>not exe</html>" * 100,
            "https://objects.githubusercontent.com/releases/bad.exe",
        )
        with patch("updater.urllib.request.urlopen", return_value=bad_header):
            with self.assertRaisesRegex(ValueError, "valid Windows executable"):
                download_installer_asset(
                    "https://github.com/Rajkumsr/Soniq-Max/releases/download/v2.5.0/bad.exe",
                    asset_name="bad.exe",
                )


if __name__ == "__main__":
    unittest.main()
