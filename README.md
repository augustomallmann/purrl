# Purrl

Serviço local para baixar vídeos de links compartilhados no iPhone. O atalho envia o link de um Reel, post do X ou vídeo do TikTok ao Raspberry Pi 3 e recebe o arquivo de vídeo.

A API usa Bottle e Waitress. A rota `GET /health` verifica se o serviço está respondendo. A rota `POST /download` usa o `yt-dlp` para retornar um MP4.

## Rodar localmente

Use Python 3.11 ou posterior e instale o FFmpeg para vídeos com faixas de áudio e vídeo separadas. No Raspberry Pi OS, o FFmpeg está no pacote `ffmpeg`.

Na pasta do projeto, execute:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
waitress-serve --listen=127.0.0.1:8080 --max-request-body-size=8192 purrl:app
```

Em outro terminal, confira a resposta:

```sh
curl --fail http://127.0.0.1:8080/health
```

A resposta esperada é `{"status": "ok"}`.

## Baixar um vídeo

Substitua o link abaixo pela URL de um Reel, post com vídeo do X ou vídeo do TikTok.

```sh
curl --fail --output video.mp4 \
  --header 'Content-Type: application/json' \
  --data '{"url":"https://www.instagram.com/reel/Chunk8-jurw/"}' \
  http://127.0.0.1:8080/download
```

O serviço processa um download por vez. Se outro download estiver em andamento, a API responde com `503`. O arquivo temporário é removido pelo servidor.

Alguns vídeos públicos podem exigir login ou estar indisponíveis para a rede do servidor. Nesses casos, a API retorna um erro e o terminal do servidor mostra o diagnóstico do `yt-dlp`.
