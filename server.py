
from flask import Flask, render_template
from flask_socketio import SocketIO, emit, join_room, leave_room
import random

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

ranks = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]
suits = ["H","D","C","S"]

rooms = {}

def value(card_rank):
    if card_rank == "A":
        return 1
    if card_rank in ["10","J","Q","K"]:
        return 0
    return int(card_rank)

def draw():
    rank = random.choice(ranks)
    suit = random.choice(suits)
    code_rank = "0" if rank == "10" else rank
    return {"rank": rank, "suit": suit, "code": code_rank + suit}

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("create_room")
def create_room(data):
    room = data["room"]
    if room not in rooms:
        rooms[room] = {"players": {}}
        emit("created", {"room": room})
    else:
        emit("exists")

@socketio.on("join")
def join(data):
    room = data["room"]
    join_room(room)

    if room not in rooms:
        emit("no_room")
        return

    if len(rooms[room]["players"]) >= 2:
        emit("full")
        return

    role = "p1" if "p1" not in rooms[room]["players"] else "p2"

    rooms[room]["players"][role] = {
        "sid": request.sid,
        "cards": [],
        "revealed": False
    }

    emit("player", {"role": role})

    if len(rooms[room]["players"]) == 2:
        socketio.emit("start", room=room)

@socketio.on("start_game")
def start_game(data):
    room = data["room"]

    for p in rooms[room]["players"]:
        rooms[room]["players"][p]["cards"] = [draw(), draw()]
        rooms[room]["players"][p]["revealed"] = False

    socketio.emit("update_cards", {
        "players": {
            p: {"count": len(rooms[room]["players"][p]["cards"])}
            for p in rooms[room]["players"]
        }
    }, room=room)

@socketio.on("hit")
def hit(data):
    room = data["room"]
    sid = request.sid

    for p in rooms[room]["players"]:
        if rooms[room]["players"][p]["sid"] == sid:
            if len(rooms[room]["players"][p]["cards"]) < 3:
                rooms[room]["players"][p]["cards"].append(draw())

    socketio.emit("update_cards", {
        "players": {
            p: {"count": len(rooms[room]["players"][p]["cards"])}
            for p in rooms[room]["players"]
        }
    }, room=room)

@socketio.on("fight")
def fight(data):
    room = data["room"]
    sid = request.sid

    for p in rooms[room]["players"]:
        if rooms[room]["players"][p]["sid"] == sid:
            rooms[room]["players"][p]["revealed"] = True

    players = rooms[room]["players"]

    if all(players[p]["revealed"] for p in players):
        def compute(cards):
            return sum(value(c["rank"]) for c in cards) % 10

        p1 = players["p1"]
        p2 = players["p2"]

        p1_score = compute(p1["cards"])
        p2_score = compute(p2["cards"])

        winner = "Tie"
        if p1_score > p2_score:
            winner = "Player 1 Wins"
        elif p2_score > p1_score:
            winner = "Player 2 Wins"

        socketio.emit("reveal", {
            "p1_cards": p1["cards"],
            "p2_cards": p2["cards"],
            "p1_score": p1_score,
            "p2_score": p2_score,
            "winner": winner
        }, room=room)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)
