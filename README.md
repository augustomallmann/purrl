# Purrl

<img src="assets/purrl.svg" width="128" height="128" alt="A smiling cat with a download arrow and tray">

Give Purrl a URL and the kitty on your Raspberry Pi will fetch the video and drop an MP4 at your feet. Share an Instagram Reel, an X post with video, or a TikTok video through the Purrl shortcut on your iPhone.

The API runs on Bottle and Waitress. `GET /health` checks whether the service is running. `POST /download` uses `yt-dlp` to fetch and return the MP4.

## Run locally

Use Python 3.11 or later. Install FFmpeg so Purrl can combine separate audio and video tracks. On Raspberry Pi OS, install the `ffmpeg` package.

From the project directory, run the following commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
waitress-serve --listen=127.0.0.1:8080 --max-request-body-size=8192 purrl:app
```

In another terminal, check that the API is responding.

```sh
curl --fail http://127.0.0.1:8080/health
```

The expected response is `{"status": "ok"}`.

## Set up the iPhone shortcut

Connect the iPhone and the server to the same local network. Stop the local server if it is running, then start Purrl from the project directory on the Raspberry Pi or Mac.

```sh
.venv/bin/waitress-serve --listen=0.0.0.0:8080 --max-request-body-size=8192 purrl:app
```

Find the server's local IP address. On Raspberry Pi OS, run `hostname -I`. On a Mac, check the active connection in **System Settings → Network**. On the iPhone, open `http://SERVER_IP:8080/health` in Safari, replacing `SERVER_IP` with that address. A response of `{"status": "ok"}` confirms the iPhone can reach Purrl. Keep this HTTP endpoint on a trusted local network.

1. In **Shortcuts**, create a shortcut named **Purrl**. In its details, turn on **Show in Share Sheet** and set the accepted input types to **URLs** and **Text**. [Apple's Share Sheet guide](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-another-app-apd163eb9f95/ios)
2. Add **Get URLs from Input** and pass it **Shortcut Input**. Add **Get Item from List** and set it to **First Item** to pick the shared link.
3. Add **Get Contents of URL** and enter `http://SERVER_IP:8080/download`. Expand the action and set **Method** to **POST** and **Request Body** to **JSON**. Add a **Text** field named `url` and set its value to the **Item from List** variable. [Apple's API request guide](https://support.apple.com/guide/shortcuts/request-your-first-api-apd58d46713f/ios)
4. Add **Save File** and use the **Contents of URL** result as its input. To save the video to Photos, use **Save to Photo Album** as the final action. [Apple's save actions guide](https://support.apple.com/guide/shortcuts/share-actions-apdaf74d75a5/ios)
5. Open a video in Instagram, X, or TikTok, open the iOS Share Sheet, and choose **Purrl**.

## Download from the terminal

Replace the example URL with the video link you want to download.

```sh
curl --fail --output video.mp4 \
  --header 'Content-Type: application/json' \
  --data '{"url":"https://www.instagram.com/reel/Chunk8-jurw/"}' \
  http://127.0.0.1:8080/download
```

Purrl processes one download at a time and returns HTTP `503` if another download is in progress. The server removes the temporary file.

Some public videos may require signing in or be unavailable from the server's network. When a download fails, the API returns an error and the server logs the `yt-dlp` diagnostic.
