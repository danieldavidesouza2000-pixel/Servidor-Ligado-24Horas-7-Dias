import os
from flask import Flask, jsonify, render_template

app = Flask(__name__)

# Status padrão em português do Brasil (modo seguro contra bloqueio do Cloudflare)
ESTADO = {
    "endereco": "Danizin.aternos.me",
    "status": "Bloqueado pelo Cloudflare",
    "jogadores": "-- / --",
    "recuperacoes": 0,
    "automacao_24h": False,
    "vigilancia_afk": False,
    "reinicio_diario": "06:00",
    "aviso": "O IP do Render foi barrado pelo Cloudflare do Aternos. As tentativas automáticas foram pausadas para não travar o painel."
}


@app.route("/")
def index():
    return render_template("index.html", estado=ESTADO)


@app.route("/ping")
def ping():
    return "OK", 200


@app.route("/status")
def status():
    return jsonify(ESTADO)


@app.route("/acao/<nome>", methods=["POST"])
def acao(nome):
    return jsonify({
        "ok": False,
        "mensagem": f"Ação '{nome}' pausada: o Cloudflare bloqueia requisições automáticas vindas do Render."
    }), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
