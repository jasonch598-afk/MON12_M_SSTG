import random
import string
import threading
import time
import uuid

from flask import Flask, jsonify, request, send_from_directory

from game import Game, ROLES

app = Flask(__name__, static_folder="static")
ROOMS = {}
LOCK = threading.Lock()


class Err(Exception):
    pass


@app.errorhandler(Err)
def on_err(e):
    return jsonify(error=str(e)), 400


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


def nm(v, default):
    return str(v or "").strip()[:10] or default


def seat(name, token):
    return dict(name=name, token=token, seen=time.time())


def new_room(host_token):
    if len(ROOMS) >= 100:  # 避免記憶體無限成長
        ROOMS.pop(next(iter(ROOMS)))
    while True:
        code = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=4))
        if code not in ROOMS:
            break
    ROOMS[code] = dict(code=code, seats=[None] * 4, host=host_token, game=None)
    return ROOMS[code]


def get_room(code):
    room = ROOMS.get(str(code or "").upper())
    if not room:
        raise Err("找不到房間")
    return room


def me(room, token):
    i = next((i for i, s in enumerate(room["seats"]) if s and s["token"] == token), None)
    if i is None:
        raise Err("你不在這個房間")
    return i


def start(room):
    bots = []
    for i, s in enumerate(room["seats"]):
        if s is None:
            room["seats"][i] = dict(name=f"電腦{ROLES[i]}", token=None, seen=0)
            bots.append(i)
    room["game"] = Game([s["name"] for s in room["seats"]], bots)


def state(room, token):
    g = room["game"]
    i = next((i for i, s in enumerate(room["seats"]) if s and s["token"] == token), None)
    if i is not None:
        room["seats"][i]["seen"] = time.time()
    if g:  # 掉線超過 90 秒的玩家由電腦接手
        for k, s in enumerate(room["seats"]):
            if k not in g.bots and time.time() - s["seen"] > 90:
                g.takeover(k)
    return dict(code=room["code"], started=bool(g), you=i, host=room["host"] == token,
                seats=[s and dict(name=s["name"]) for s in room["seats"]],
                game=g.view(i) if g else None)


def body():
    return request.get_json(silent=True) or {}


@app.post("/api/solo")
def solo():
    b, token = body(), uuid.uuid4().hex
    k = b.get("seat")
    if k not in range(4):
        raise Err("請選擇角色")
    with LOCK:
        room = new_room(token)
        room["seats"][k] = seat(nm(b.get("name"), "玩家"), token)
        start(room)
        return jsonify(code=room["code"], token=token)


@app.post("/api/create")
def create():
    b, token = body(), uuid.uuid4().hex
    with LOCK:
        room = new_room(token)
        room["seats"][0] = seat(nm(b.get("name"), "玩家"), token)
        return jsonify(code=room["code"], token=token)


@app.post("/api/join")
def join():
    b, token = body(), uuid.uuid4().hex
    with LOCK:
        room = get_room(b.get("code"))
        if room["game"]:
            raise Err("遊戲已經開始")
        free = [i for i, s in enumerate(room["seats"]) if s is None]
        if not free:
            raise Err("房間已滿")
        room["seats"][free[0]] = seat(nm(b.get("name"), f"玩家{free[0] + 1}"), token)
        return jsonify(code=room["code"], token=token)


@app.get("/api/room/<code>")
def room_state(code):
    with LOCK:
        return jsonify(state(get_room(code), request.args.get("token")))


@app.post("/api/sit")
def sit():
    b = body()
    with LOCK:
        room = get_room(b.get("code"))
        i, k = me(room, b.get("token")), b.get("seat")
        if room["game"] or k not in range(4) or room["seats"][k] is not None:
            raise Err("無法換到這個座位")
        room["seats"][k], room["seats"][i] = room["seats"][i], None
        return jsonify(state(room, b.get("token")))


@app.post("/api/start")
def start_game():
    b = body()
    with LOCK:
        room = get_room(b.get("code"))
        me(room, b.get("token"))
        if room["host"] != b.get("token"):
            raise Err("只有房主可以開始")
        if not room["game"]:
            start(room)
        return jsonify(state(room, b.get("token")))


@app.post("/api/act")
def act():
    b = body()
    with LOCK:
        room = get_room(b.get("code"))
        i = me(room, b.get("token"))
        g = room["game"]
        pr = g and g.prompt
        if not pr or pr["who"] != i or not g.act(b.get("choice")):
            raise Err("現在不是你的回合")
        return jsonify(state(room, b.get("token")))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
