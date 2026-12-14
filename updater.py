"""On-demand GitHub Releases update checker and verified installer downloader."""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
import re
import sys
import tempfile
from urllib.parse import urlparse
import urllib.request

from constants import APP_VERSION

GITHUB_LATEST_RELEASE_URL = "https://api.github.com/repos/Rajkumsr/Soniq-Max/releases/latest"
ALLOWED_UPDATE_HOSTS = (
    "github.com",
    "api.github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "github-releases.githubusercontent.com",
)
_SAME_VERSION_BUILD_GRACE_SECONDS = 1800.0  # Avoid false positives between local compile & immediate upload


@dataclass(frozen=True)
class UpdateInfo:
    status: str  # "update_available" | "up_to_date"
    current_version: str
    latest_version: str
    release_url: str
    asset_name: str = ""
    asset_url: str = ""
    asset_size: int = 0
    asset_updated_at: str = ""
    release_notes: str = ""
    is_same_version_tweak: bool = False


def parse_version_tuple(version_str):
    """Extract numeric version tuple from strings like 'v2.5.0' or '2.5.1-beta'."""
    if not isinstance(version_str, str):
        return (0,)
    nums = [int(part) for part in re.findall(r"\d+", version_str)]
    return tuple(nums) if nums else (0,)


def _parse_iso_timestamp(iso_str):
    if not iso_str or not isinstance(iso_str, str):
        return None
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return None


def is_allowed_update_url(url):
    """Allow only HTTPS URLs hosted on GitHub or GitHub release-asset domains."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https":
        return False
    return host in ALLOWED_UPDATE_HOSTS or host.endswith(".githubusercontent.com")


def find_installer_asset(release_data):
    """Return the Windows setup .exe asset dict from a GitHub release payload, if present."""
    assets = release_data.get("assets") or []
    exe_assets = [
        a for a in assets
        if isinstance(a, dict)
        and str(a.get("name", "")).lower().endswith(".exe")
        and is_allowed_update_url(a.get("browser_download_url", ""))
    ]
    for asset in exe_assets:
        if "setup" in str(asset.get("name", "")).lower():
            return asset
    return exe_assets[0] if exe_assets else None


def get_local_build_timestamp():
    """Return local executable mtime when frozen, else None."""
    target = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
    try:
        return os.path.getmtime(target)
    except OSError:
        return None


def evaluate_release_payload(release_data, current_version=APP_VERSION, local_build_ts=None):
    """Compare GitHub release metadata against the running version and build timestamp."""
    if not isinstance(release_data, dict):
        raise ValueError("Invalid GitHub release payload.")

    tag_name = str(release_data.get("tag_name") or "").strip()
    release_url = str(release_data.get("html_url") or "https://github.com/Rajkumsr/Soniq-Max/releases").strip()
    if not tag_name:
        raise ValueError("GitHub release metadata did not include a tag_name.")

    latest_ver_str = tag_name.lstrip("vV")
    cur_tuple = parse_version_tuple(current_version)
    lat_tuple = parse_version_tuple(latest_ver_str)

    asset = find_installer_asset(release_data)
    asset_name = str(asset.get("name", "")) if asset else ""
    asset_url = str(asset.get("browser_download_url", "")) if asset else ""
    asset_size = int(asset.get("size") or 0) if asset else 0
    asset_updated_at = str(asset.get("updated_at") or release_data.get("published_at") or "") if asset else ""
    release_notes = str(release_data.get("body") or "").strip()

    if lat_tuple > cur_tuple:
        return UpdateInfo(
            status="update_available",
            current_version=current_version,
            latest_version=latest_ver_str,
            release_url=release_url,
            asset_name=asset_name,
            asset_url=asset_url,
            asset_size=asset_size,
            asset_updated_at=asset_updated_at,
            release_notes=release_notes,
            is_same_version_tweak=False,
        )

    # Also detect refreshed installer uploads (tweaks) published under the current release tag
    remote_ts = _parse_iso_timestamp(asset_updated_at)
    if (
        lat_tuple == cur_tuple
        and asset_url
        and local_build_ts is not None
        and remote_ts is not None
        and remote_ts > (local_build_ts + _SAME_VERSION_BUILD_GRACE_SECONDS)
    ):
        return UpdateInfo(
            status="update_available",
            current_version=current_version,
            latest_version=latest_ver_str,
            release_url=release_url,
            asset_name=asset_name,
            asset_url=asset_url,
            asset_size=asset_size,
            asset_updated_at=asset_updated_at,
            release_notes=release_notes,
            is_same_version_tweak=True,
        )

    return UpdateInfo(
        status="up_to_date",
        current_version=current_version,
        latest_version=latest_ver_str,
        release_url=release_url,
        asset_name=asset_name,
        asset_url=asset_url,
        asset_size=asset_size,
        asset_updated_at=asset_updated_at,
        release_notes=release_notes,
        is_same_version_tweak=False,
    )


def check_github_update(current_version=APP_VERSION, local_build_ts=None, timeout=8.0):
    """Fetch latest GitHub release metadata on demand and return UpdateInfo."""
    if local_build_ts is None and getattr(sys, "frozen", False):
        local_build_ts = get_local_build_timestamp()

    req = urllib.request.Request(
        GITHUB_LATEST_RELEASE_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"SONIQ-MAX-PRO/{current_version}",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if not is_allowed_update_url(resp.geturl()):
            raise ValueError(f"Blocked unexpected update redirect host: {resp.geturl()}")
        payload = json.loads(resp.read().decode("utf-8"))

    return evaluate_release_payload(
        payload,
        current_version=current_version,
        local_build_ts=local_build_ts,
    )


def download_installer_asset(download_url, asset_name="SONIQ_MAX_Setup.exe", expected_size=0, progress_cb=None, timeout=60.0):
    """Download the verified setup .exe into a temporary file and validate PE header/size."""
    if not is_allowed_update_url(download_url):
        raise ValueError(f"Refusing untrusted download URL: {download_url}")

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(asset_name or "SONIQ_MAX_Setup.exe"))
    if not safe_name.lower().endswith(".exe"):
        safe_name += ".exe"

    dest_path = os.path.join(tempfile.gettempdir(), safe_name)
    tmp_path = dest_path + ".part"

    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": f"SONIQ-MAX-PRO/{APP_VERSION}"},
    )
    total_bytes = int(expected_size or 0)
    downloaded = 0

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if not is_allowed_update_url(resp.geturl()):
                raise ValueError(f"Blocked untrusted redirect target: {resp.geturl()}")
            if total_bytes <= 0:
                header_len = resp.headers.get("Content-Length")
                if header_len and header_len.isdigit():
                    total_bytes = int(header_len)

            with open(tmp_path, "wb") as out_file:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    if downloaded == 0 and chunk[:2] != b"MZ":
                        raise ValueError("Downloaded file is not a valid Windows executable.")
                    out_file.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        progress_cb(downloaded, total_bytes)

        if downloaded < 1024:
            raise ValueError("Downloaded installer file is unexpectedly small.")
        if expected_size and downloaded != int(expected_size):
            raise ValueError(f"Downloaded size mismatch ({downloaded} != {expected_size} bytes).")

        os.replace(tmp_path, dest_path)
        return dest_path
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        except OSError:
            pass
        raise
