"""項囍頭家 - Flask 後端

注意：遊戲狀態存在記憶體裡，所以部署時只能使用「單一 worker」
（見 render.yaml / Procfile 的 gunicorn 參數）。
"""
import os
import threading
import time
import uuid

from flask import Flask, jsonify, request, send_from_directory

from game import Game, GameError

app = Flask(__name__, static_folder="static", static_url_path="/static")

GAMES = {}
LOCK = threading.Lock()
TTL_SECONDS = 6 * 60 * 60   # 閒置 6 小時的遊戲會被清除
MAX_GAMES = 500


def cleanup():
    """移除過期遊戲（呼叫前需已取得 LOCK）。"""
    now = time.time()
    for gid in [g for g, game in GAMES.items() if now - game.updated > TTL_SECONDS]:
        del GAMES[gid]


def error(message, status):
    return jsonify(error=message), status


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/healthz")
def healthz():
    return "ok"


@app.post("/api/games")
def create_game():
    data = request.get_json(silent=True) or {}
    names = data.get("names")
    if not isinstance(names, list):
        return error("請提供四位玩家名稱", 400)

    try:
        game = Game(names)
    except GameError as e:
        return error(str(e), 400)

    with LOCK:
        cleanup()
        if len(GAMES) >= MAX_GAMES:
            return error("伺服器遊戲數量已滿，請稍後再試", 503)
        gid = uuid.uuid4().hex[:12]
        GAMES[gid] = game
        return jsonify(id=gid, state=game.view())


@app.get("/api/games/<gid>")
def get_game(gid):
    with LOCK:
        game = GAMES.get(gid)
        if game is None:
            return error("遊戲不存在或已過期，請重新開始", 404)
        game.touch()
        return jsonify(state=game.view())


@app.post("/api/games/<gid>/action")
def game_action(gid):
    data = request.get_json(silent=True) or {}
    with LOCK:
        game = GAMES.get(gid)
        if game is None:
            return error("遊戲不存在或已過期，請重新開始", 404)
        try:
            game.act(data)
        except GameError as e:
            return error(str(e), 400)
        return jsonify(state=game.view())


@app.delete("/api/games/<gid>")
def delete_game(gid):
    with LOCK:
        GAMES.pop(gid, None)
    return "", 204


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
