// Fala com o servidor local. Fica aqui (e não na página) para não ser bloqueado
// pelas regras de segurança do YouTube.
const SERVER = "http://127.0.0.1:5050";

async function call(path, options) {
  try {
    const r = await fetch(SERVER + path, options);
    const data = await r.json();
    if (!r.ok) return { error: data.error || "Erro no servidor." };
    return data;
  } catch (e) {
    return { error: "Servidor desligado. Ele precisa estar rodando no Mac." };
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (msg.cmd === "start") {
    call("/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: msg.url, type: msg.type }),
    }).then(reply);
  } else if (msg.cmd === "status") {
    call("/jobs/" + msg.id).then(reply);
  }
  return true; // resposta assíncrona
});
