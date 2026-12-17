import json
import ssl
import urllib.error
import urllib.request
from PyQt6.QtCore import QThread, pyqtSignal

from engine import APP_VERSION

GITHUB_LATEST_RELEASE_API = "https://api.github.com/repos/ittihadista/XPERT-BEAM-STRUCTURAL-ANALYSIS/releases/latest"
GITHUB_RELEASES_PAGE = "https://github.com/ittihadista/XPERT-BEAM-STRUCTURAL-ANALYSIS/releases/latest"


def parse_semver(ver_str):
    """Parse a semantic version string into (numeric_tuple, is_prerelease).
    Returns None if the string cannot be parsed."""
    if not ver_str:
        return None
    s = str(ver_str).strip()
    if s.startswith(('v', 'V')):
        s = s[1:].strip()
    is_pre = False
    if '-' in s:
        s, suffix = s.split('-', 1)
        if suffix.strip():
            is_pre = True
    parts = s.split('.')
    if not parts or not all(p.isdigit() for p in parts):
        return None
    return (tuple(int(p) for p in parts), is_pre)


def is_newer_version(latest_tag, current_version):
    """Return True if latest_tag represents a stable release strictly newer
    than current_version. Pre-release tags are ignored."""
    parsed_latest = parse_semver(latest_tag)
    parsed_current = parse_semver(current_version)
    if parsed_latest is None or parsed_current is None:
        return False
    lat_nums, lat_pre = parsed_latest
    cur_nums, cur_pre = parsed_current
    if lat_pre:
        return False
    max_len = max(len(lat_nums), len(cur_nums))
    lat_padded = lat_nums + (0,) * (max_len - len(lat_nums))
    cur_padded = cur_nums + (0,) * (max_len - len(cur_nums))
    if lat_padded != cur_padded:
        return lat_padded > cur_padded
    return cur_pre and not lat_pre


def parse_release_payload(data, current_version=APP_VERSION):
    """Parse GitHub Releases /latest JSON payload into (status, info_dict)."""
    if not isinstance(data, dict):
        return ('error', {'message': 'Invalid release response format.'})
    if data.get('draft', False) or data.get('prerelease', False):
        return ('up_to_date', {})
    tag_name = str(data.get('tag_name', '')).strip()
    if not tag_name:
        return ('no_release', {'url': GITHUB_RELEASES_PAGE})

    html_url = str(data.get('html_url') or GITHUB_RELEASES_PAGE)
    dl_url = html_url
    for asset in data.get('assets', []) or []:
        name = str(asset.get('name', '')).lower()
        b_url = asset.get('browser_download_url')
        if name.endswith('.exe') and b_url:
            dl_url = str(b_url)
            break

    if is_newer_version(tag_name, current_version):
        return ('update_available', {
            'tag': tag_name,
            'version': tag_name.lstrip('vV'),
            'name': str(data.get('name') or tag_name),
            'body': str(data.get('body') or ''),
            'download_url': dl_url,
            'html_url': html_url,
        })
    return ('up_to_date', {
        'tag': tag_name,
        'version': tag_name.lstrip('vV'),
    })


def check_for_updates_sync(current_version=APP_VERSION, timeout=4):
    """Query GitHub Releases API synchronously with a short timeout."""
    req = urllib.request.Request(
        GITHUB_LATEST_RELEASE_API,
        headers={
            'User-Agent': f'XpertBeamAnalysis/{current_version}',
            'Accept': 'application/vnd.github+json',
        },
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read().decode('utf-8')
            data = json.loads(raw)
            return parse_release_payload(data, current_version)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ('no_release', {'url': GITHUB_RELEASES_PAGE})
        return ('error', {'message': f'HTTP {e.code}: {e.reason}'})
    except Exception as e:
        return ('error', {'message': str(e)})


class UpdateCheckThread(QThread):
    finished_check = pyqtSignal(str, dict)

    def __init__(self, current_version=APP_VERSION, parent=None):
        super().__init__(parent)
        self.current_version = current_version

    def run(self):
        status, info = check_for_updates_sync(self.current_version)
        self.finished_check.emit(status, info)
