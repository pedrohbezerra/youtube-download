(() => {
  const SERVER = "http://127.0.0.1:5050";
  let host = null;

  function isVideoPage() {
    return location.pathname === "/watch" || location.pathname.startsWith("/shorts/");
  }

  function build() {
    host = document.createElement("div");
    host.id = "ytdl-ext-host";
    const root = host.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        .box { position: fixed; right: 20px; bottom: 20px; z-index: 2147483647;
               display: flex; flex-direction: column; gap: 6px; align-items: flex-end;
               font: 600 13px -apple-system, system-ui, sans-serif; }
        .row { display: flex; gap: 6px; }
        button { border: 0; border-radius: 999px; padding: 9px 14px; color: #fff; cursor: pointer;
                 font: inherit; box-shadow: 0 2px 10px rgba(0,0,0,.3); }
        button:disabled { opacity: .6; cursor: wait; }
        .mp3 { background: #d93025; }
        .mp4 { background: #2b6de8; }
        .msg { background: rgba(20,20,20,.9); color: #fff; padding: 6px 10px; border-radius: 8px;
               max-width: 280px; display: none; }
        .msg.show { display: block; }
      </style>
      <div class="box">
        <div class="msg"></div>
        <div class="row">
          <button class="mp3" data-type="audio">⬇ MP3</button>
          <button class="mp4" data-type="video">⬇ MP4</button>
        </div>
      </div>`;
    const msg = root.querySelector(".msg");
    const buttons = root.querySelectorAll("button");

    const show = (text, hideAfter) => {
      msg.textContent = text;
      msg.classList.add("show");
      if (hideAfter) setTimeout(() => msg.classList.remove("show"), hideAfter);
    };
    const send = (m) => new Promise((res) => chrome.runtime.sendMessage(m, res));

    buttons.forEach((b) =>
      b.addEventListener("click", async () => {
        const type = b.dataset.type;
        const label = type === "video" ? "vídeo" : "áudio";
        buttons.forEach((x) => (x.disabled = true));
        show(`Preparando o ${label}…`);
        try {
          const job = await send({ cmd: "start", url: location.href, type });
          if (!job || job.error) throw new Error(job ? job.error : "Sem resposta da extensão.");
          while (true) {
            await new Promise((r) => setTimeout(r, 1000));
            const s = await send({ cmd: "status", id: job.id });
            if (!s || s.error) throw new Error(s ? s.error : "Sem resposta da extensão.");
            if (s.state === "done") break;
            show(s.state === "converting" ? "Convertendo…" : `Baixando ${s.progress}%`);
          }
          // O servidor responde como anexo: o Safari salva em Downloads sem sair da página
          const a = document.createElement("a");
          a.href = `${SERVER}/jobs/${job.id}/file`;
          a.style.display = "none";
          document.body.appendChild(a);
          a.click();
          a.remove();
          show("Pronto! Veja na pasta Downloads.", 4000);
        } catch (e) {
          show(e.message, 6000);
        } finally {
          buttons.forEach((x) => (x.disabled = false));
        }
      })
    );
  }

  // O YouTube troca de vídeo sem recarregar a página, então checamos sempre
  function update() {
    if (isVideoPage()) {
      if (!host) build();
      if (!host.isConnected) document.documentElement.appendChild(host);
    } else if (host && host.isConnected) {
      host.remove();
    }
  }

  update();
  document.addEventListener("yt-navigate-finish", update);
  setInterval(update, 1500);
})();
