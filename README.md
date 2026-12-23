# Purrl

Serviço local para baixar vídeos de links compartilhados no iPhone. O atalho envia o link de um Reel, post do X ou vídeo do TikTok ao Raspberry Pi 3 e recebe o arquivo de vídeo.

O projeto usa Python. O servidor HTTP recebe as solicitações do atalho, e o `yt-dlp` fica responsável por obter os vídeos.
