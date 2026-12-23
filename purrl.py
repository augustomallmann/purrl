import logging
from tempfile import TemporaryDirectory
from threading import Lock

from bottle import Bottle, HTTPError, request, response

from downloader import DownloadError, download_video

app = Bottle()
download_lock = Lock()
logger = logging.getLogger(__name__)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/download")
def download():
    try:
        payload = request.json
    except HTTPError as error:
        response.status = error.status_code
        return {"error": "Envie um objeto JSON com o campo url."}

    if not isinstance(payload, dict) or not isinstance(payload.get("url"), str):
        response.status = 400
        return {"error": "Envie um objeto JSON com o campo url."}

    if not download_lock.acquire(blocking=False):
        response.status = 503
        response.set_header("Retry-After", "5")
        return {"error": "Já há um download em andamento. Tente novamente."}

    try:
        with TemporaryDirectory(prefix="purrl-") as directory:
            video = download_video(payload["url"], directory)
            response.content_type = "video/mp4"
            response.content_length = video.stat().st_size
            response.set_header("Content-Disposition", 'attachment; filename="video.mp4"')
            response.set_header("Cache-Control", "no-store")
            # Linux and macOS can stream from an open file after its path is removed.
            return video.open("rb")
    except ValueError as error:
        response.status = 400
        return {"error": str(error)}
    except TimeoutError as error:
        response.status = 504
        return {"error": str(error)}
    except DownloadError as error:
        logger.warning("Falha no download: %s", error)
        response.status = 502
        return {"error": "Não foi possível baixar o vídeo."}
    finally:
        download_lock.release()
