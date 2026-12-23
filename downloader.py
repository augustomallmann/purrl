import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class DownloadError(Exception):
    pass


DIRECT_LINKS = {
    "instagram": (
        "www.instagram.com",
        r"/(?:(?!share/)[\w.]+/)?(?:reels?/(?!audio(?:/|$))|(?:p|tv)/)[\w-]+/?",
    ),
    "twitter": ("x.com", r"/(?:[\w]+/status|i/web/status|statuses)/[0-9]+(?:/video/[0-9]+)?/?"),
    "tiktok": ("www.tiktok.com", r"/(?:@[\w.-]+/video|share/video|embed)/[0-9]+/?"),
}
PLATFORMS = {
    "www.instagram.com": "instagram",
    "instagram.com": "instagram",
    "x.com": "twitter",
    "www.x.com": "twitter",
    "twitter.com": "twitter",
    "www.twitter.com": "twitter",
    "mobile.twitter.com": "twitter",
    "t.co": "twitter",
    "www.tiktok.com": "tiktok",
    "tiktok.com": "tiktok",
    "vm.tiktok.com": "tiktok",
    "vt.tiktok.com": "tiktok",
}
SHORT_LINKS = {
    "www.instagram.com": r"/share/(?:reel/|p/)?[\w-]+/?",
    "instagram.com": r"/share/(?:reel/|p/)?[\w-]+/?",
    "t.co": r"/[A-Za-z0-9]+/?",
    "www.tiktok.com": r"/t/[A-Za-z0-9]+/?",
    "tiktok.com": r"/t/[A-Za-z0-9]+/?",
    "vm.tiktok.com": r"/[A-Za-z0-9]+/?",
    "vt.tiktok.com": r"/[A-Za-z0-9]+/?",
}
MP4_FORMAT = (
    "b[ext=mp4][vcodec^=avc][acodec^=mp4a]/"
    "bv[ext=mp4][vcodec^=avc]+ba[ext=m4a][acodec^=mp4a]/"
    "b[ext=mp4]/bv[ext=mp4]+ba[ext=m4a]/"
    "bv[ext=mp4]"
)


def _parse_url(value):
    message = "Envie um link de vídeo do Instagram, X ou TikTok."
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError(message)

    value = value.strip()
    if not value.isascii() or any(ord(character) <= 32 or ord(character) == 127 for character in value):
        raise ValueError(message)

    try:
        parts = urlsplit(value)
    except ValueError:
        raise ValueError(message) from None

    host = parts.netloc.lower()
    platform = PLATFORMS.get(host)
    if parts.scheme != "https" or platform is None:
        raise ValueError(message)

    short_pattern = SHORT_LINKS.get(host)
    if short_pattern and re.fullmatch(short_pattern, parts.path, flags=re.ASCII):
        return platform, urlunsplit(("https", host, parts.path, parts.query, "")), True

    canonical_host, path_pattern = DIRECT_LINKS[platform]
    if host in {"t.co", "vm.tiktok.com", "vt.tiktok.com"} or not re.fullmatch(
        path_pattern, parts.path, flags=re.ASCII
    ):
        raise ValueError(message)

    return platform, urlunsplit(("https", canonical_host, parts.path, "", "")), False


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _resolve_url(value):
    platform, url, is_short = _parse_url(value)
    if not is_short:
        return url

    opener = build_opener(_NoRedirect())
    for _ in range(3):
        try:
            with opener.open(Request(url), timeout=5):
                break
        except HTTPError as error:
            with error:
                location = error.headers.get("Location")
                if error.code not in {301, 302, 303, 307, 308} or not location:
                    raise DownloadError("O link curto não pôde ser aberto.") from error
        except URLError as error:
            raise DownloadError("O link curto não pôde ser aberto.") from error
        except TimeoutError as error:
            raise TimeoutError("O link curto demorou para responder.") from error

        try:
            next_platform, url, is_short = _parse_url(urljoin(url, location))
        except ValueError as error:
            raise DownloadError("O link curto não aponta para um vídeo suportado.") from error
        if next_platform != platform:
            raise DownloadError("O link curto aponta para outra plataforma.")
        if not is_short:
            return url

    raise DownloadError("O link curto não levou a um vídeo.")


def download_video(value, directory):
    url = _resolve_url(value)
    output = Path(directory) / "video.mp4"
    command = [
        sys.executable, "-m", "yt_dlp",
        "--ignore-config", "--no-cache-dir", "--no-progress", "--quiet",
        "--use-extractors", "Instagram,twitter,TikTok",
        "--no-playlist", "--playlist-items", "1", "--abort-on-error",
        "--socket-timeout", "8", "--retries", "1", "--fragment-retries", "1",
        "--extractor-retries", "1",
        "--format", MP4_FORMAT,
        "--merge-output-format", "mp4",
        "--output", "video.%(ext)s",
        "--", url,
    ]

    with subprocess.Popen(
        command,
        cwd=directory,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
    ) as process:
        try:
            _, stderr = process.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate()
            raise TimeoutError("O download demorou mais de 60 segundos.") from None

    if process.returncode or not output.is_file() or output.stat().st_size == 0:
        raise DownloadError(stderr.strip() or "O yt-dlp não produziu um MP4.")
    return output
