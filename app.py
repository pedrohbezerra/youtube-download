import os
import re
import shutil
import tempfile
import threading
import time
import uuid

from flask import Flask, after_this_request, jsonify, request, send_file, send_from_directory
import yt_dlp

app = Flask(__name__, static_folder=None)
BASE = os.path.dirname(os.path.abspath(__file__))
YT_RE = re.compile(r"^https?://(www\.|m\.|music\.)?(youtube\.com|youtu\.be)/", re.I)

# ffmpeg do Homebrew, para quando o servidor roda em segundo plano (sem PATH do terminal)
os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", "")


def ydl_options(kind, folder, hook=None):
    opts = {
        "outtmpl": os.path.join(folder, "%(title)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    if kind == "video":
        # H.264 + AAC em MP4: abre no QuickTime e em qualquer lugar
        opts["format"] = "bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b"
        opts["merge_output_format"] = "mp4"
    else:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    if hook:
        opts["progress_hooks"] = [hook]
    return opts


def find_output(folder, kind):
    ext = ".mp4" if kind == "video" else ".mp3"
    files = [f for f in os.listdir(folder) if f.endswith(ext)]
    return os.path.join(folder, files[0]) if files else None


# ---------- Fila de downloads (usada pela extensão) ----------

jobs = {}
lock = threading.Lock()


def run_job(job_id):
    job = jobs[job_id]

    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                job["progress"] = int(d.get("downloaded_bytes", 0) * 100 / total)
        elif d["status"] == "finished":
            job["state"] = "converting"

    try:
        with yt_dlp.YoutubeDL(ydl_options(job["kind"], job["dir"], hook)) as ydl:
            ydl.extract_info(job["url"], download=True)
        path = find_output(job["dir"], job["kind"])
        if not path:
            raise RuntimeError("arquivo não foi gerado")
        job.update(state="done", path=path, progress=100)
    except Exception as e:
        job.update(state="error", error=str(e))


def cleanup_old_jobs():
    now = time.time()
    with lock:
        for jid in [j for j, v in jobs.items() if now - v["created"] > 3600]:
            shutil.rmtree(jobs.pop(jid)["dir"], ignore_errors=True)


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


@app.get("/ping")
def ping():
    return jsonify(ok=True)


@app.route("/jobs", methods=["POST", "OPTIONS"])
def create_job():
    if request.method == "OPTIONS":
        return "", 204
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    kind = "video" if data.get("type") == "video" else "audio"
    if not YT_RE.match(url):
        return jsonify(error="Link inválido do YouTube."), 400
    cleanup_old_jobs()
    job_id = uuid.uuid4().hex
    jobs[job_id] = dict(url=url, kind=kind, dir=tempfile.mkdtemp(), state="downloading",
                        progress=0, created=time.time())
    threading.Thread(target=run_job, args=(job_id,), daemon=True).start()
    return jsonify(id=job_id)


@app.get("/jobs/<job_id>")
def job_status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify(error="Download não encontrado."), 404
    return jsonify(state=job["state"], progress=job["progress"], error=job.get("error"))


@app.get("/jobs/<job_id>/file")
def job_file(job_id):
    job = jobs.get(job_id)
    if not job or job["state"] != "done":
        return "Arquivo não disponível.", 404
    mime = "video/mp4" if job["kind"] == "video" else "audio/mpeg"
    return send_file(job["path"], as_attachment=True,
                     download_name=os.path.basename(job["path"]), mimetype=mime)


# ---------- Site ----------

@app.get("/")
def index():
    return send_from_directory(BASE, "index.html")


@app.post("/download")
def download():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    kind = "video" if data.get("type") == "video" else "audio"
    if not YT_RE.match(url):
        return jsonify(error="Cole um link válido do YouTube."), 400

    tmp = tempfile.mkdtemp()
    try:
        with yt_dlp.YoutubeDL(ydl_options(kind, tmp)) as ydl:
            ydl.extract_info(url, download=True)
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return jsonify(error=f"Falha ao baixar: {e}"), 500

    path = find_output(tmp, kind)
    if not path:
        shutil.rmtree(tmp, ignore_errors=True)
        return jsonify(error="Não foi possível gerar o arquivo."), 500

    @after_this_request
    def cleanup(resp):
        resp.call_on_close(lambda: shutil.rmtree(tmp, ignore_errors=True))
        return resp

    mime = "video/mp4" if kind == "video" else "audio/mpeg"
    return send_file(path, as_attachment=True, download_name=os.path.basename(path), mimetype=mime)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, threaded=True)
