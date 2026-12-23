# Purrl

Serviço local para baixar vídeos de links compartilhados no iPhone. O atalho envia o link de um Reel, post do X ou vídeo do TikTok ao Raspberry Pi 3 e recebe o arquivo de vídeo.

A API usa Bottle e Waitress. A rota `GET /health` verifica se o serviço está respondendo. A integração com o `yt-dlp` e o Atalho do iPhone são etapas seguintes.

## Rodar localmente

Use Python 3.11 ou posterior. Na pasta do projeto, execute:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
waitress-serve --listen=127.0.0.1:8080 purrl:app
```

Em outro terminal, confira a resposta:

```sh
curl --fail http://127.0.0.1:8080/health
```

A resposta esperada é `{"status": "ok"}`.
