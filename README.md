# YouTube Download

Site local e extensão do Safari para baixar o áudio (MP3) ou o vídeo (MP4) de vídeos do YouTube.

- **Site:** cole o link e escolha MP3 ou MP4 em `http://localhost:5050`.
- **Extensão do Safari:** adiciona os botões **⬇ MP3** e **⬇ MP4** no canto das páginas de vídeo do YouTube.

Tudo roda no seu Mac: a extensão envia o link para o servidor local (`app.py`), que usa o [yt-dlp](https://github.com/yt-dlp/yt-dlp) para baixar e o ffmpeg para converter.

## Requisitos

- macOS com Xcode (só para a extensão)
- Homebrew

```bash
brew install python@3.12 ffmpeg deno
```

O `deno` é necessário porque o YouTube exige a execução de JavaScript para liberar muitos vídeos.

## Servidor

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Depois, abra `http://localhost:5050`.

### Iniciar com o Mac (opcional)

Crie `~/Library/LaunchAgents/local.ytdownload.server.plist` apontando para o `python` do `.venv` e para o `app.py`, com `RunAtLoad` e `KeepAlive` ativados e `/opt/homebrew/bin` no `PATH`. Em seguida, rode:

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.ytdownload.server.plist
```

## Extensão do Safari

O código fica em `extension/`, e o projeto do Xcode, gerado com `safari-web-extension-converter`, fica em `xcode/`.

1. Abra `xcode/YouTube Download/YouTube Download.xcodeproj` no Xcode.
2. Em *Signing & Capabilities*, escolha o seu time (uma conta Apple gratuita serve) nos dois targets.
3. Compile e rode. Depois, no Safari, abra **Ajustes › Extensões** e ative **YouTube Download**.
4. Em um vídeo do YouTube, permita o acesso da extensão ao site.

Com uma conta gratuita, a assinatura vence em cerca de 7 dias. Quando vencer, compile de novo.

## API do servidor

| Rota | O que faz |
|---|---|
| `POST /download` `{url, type}` | Baixa e devolve o arquivo (usada pelo site) |
| `POST /jobs` `{url, type}` | Inicia um download em segundo plano e devolve `{id}` |
| `GET /jobs/<id>` | Devolve o estado e o progresso |
| `GET /jobs/<id>/file` | Devolve o arquivo pronto |

`type` é `audio` (MP3) ou `video` (MP4).

## Problemas comuns

- **"Video is not available"** ou downloads falhando: atualize o yt-dlp com `.venv/bin/pip install -U "yt-dlp[default]"` e confira se o `deno` está instalado.

## Aviso

Baixar conteúdo do YouTube pode violar os Termos de Serviço da plataforma. Use apenas para vídeos seus ou que você tenha direito de baixar.
