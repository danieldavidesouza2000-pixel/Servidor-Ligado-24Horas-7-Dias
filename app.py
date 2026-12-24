import os
import threading
import time
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from python_aternos import Client

app = Flask(__name__)

# Estado das automações em memória
automation = {
    "auto_restart_afk": False,
    "daily_restart": False,
    "daily_time": "06:00",
    "recoveries": 0,
    "last_log": "Pronto.",
}

def get_server():
    session = os.environ.get("ATERNOS_SESSION", "").strip()
    if not session:
        raise RuntimeError("Variável ATERNOS_SESSION não configurada no Render.")
    client = Client()
    client.login_with_session(session)
    servers = client.account.list_servers()
    if not servers:
        raise RuntimeError("Nenhum servidor encontrado nesta conta.")
    # Pega o primeiro servidor (ex: Danizin.aternos.me)
    return servers[0]

def background_worker():
    last_daily_run = ""
    while True:
        try:
            if automation["auto_restart_afk"] or automation["daily_restart"]:
                srv = get_server()
                srv.fetch()
                status = str(srv.status).lower()

                # Vigilância AFK: se estiver offline, tenta iniciar
                if automation["auto_restart_afk"] and "offline" in status:
                    srv.start()
                    automation["recoveries"] += 1
                    automation["last_log"] = f"Vigilância AFK iniciou o servidor ({datetime.now().strftime('%H:%M:%S')})."

                # Reinício Diário no horário escolhido
                if automation["daily_restart"]:
                    now_hm = datetime.now().strftime("%H:%M")
                    today = datetime.now().strftime("%Y-%m-%d")
                    if now_hm == automation["daily_time"] and last_daily_run != today:
                        if "online" in status:
                            srv.restart()
                            last_daily_run = today
                            automation["last_log"] = f"Reinício diário executado às {now_hm}."
        except Exception as e:
            automation["last_log"] = f"Erro no worker: {e}"

        # Checa a cada 60 segundos para não tomar bloqueio do Aternos
        time.sleep(60)

# Inicia o robô em segundo plano
threading.Thread(target=background_worker, daemon=True).start()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/ping")
def ping():
    return "OK", 200

@app.route("/api/status")
def status():
    try:
        srv = get_server()
        srv.fetch()
        return jsonify({
            "ok": True,
            "domain": srv.domain,
            "port": srv.port,
            "address": srv.address,
            "version": srv.version,
            "software": srv.software,
            "status": srv.status,
            "players": srv.players_count,
            "slots": srv.slots,
            "automation": automation,
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e), "automation": automation}), 500

@app.route("/api/action/<cmd>", methods=["POST"])
def action(cmd):
    try:
        srv = get_server()
        srv.fetch()
        if cmd == "start":
            srv.start()
            automation["last_log"] = "Comando Iniciar enviado."
        elif cmd == "restart":
            srv.restart()
            automation["last_log"] = "Comando Reiniciar enviado."
        elif cmd == "stop":
            srv.stop()
            automation["last_log"] = "Comando Parar enviado."
        else:
            return jsonify({"ok": False, "error": "Comando inválido"}), 400
        return jsonify({"ok": True, "message": automation["last_log"]})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/automation", methods=["POST"])
def update_automation():
    data = request.get_json(silent=True) or {}
    if "auto_restart_afk" in data:
        automation["auto_restart_afk"] = bool(data["auto_restart_afk"])
    if "daily_restart" in data:
        automation["daily_restart"] = bool(data["daily_restart"])
    if "daily_time" in data and isinstance(data["daily_time"], str):
        automation["daily_time"] = data["daily_time"]
    automation["last_log"] = "Automações atualizadas."
    return jsonify({"ok": True, "automation": automation})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
