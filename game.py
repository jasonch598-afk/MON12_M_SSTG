"""項囍頭家 - 遊戲邏輯（與 Flask / 網頁完全無關，可單獨測試）"""
import random
import time

ROLES = ["老大", "大伯", "小三", "孫女"]
TOTAL_ROUNDS = 9
START_CHIPS = 5
UNCLE_BONUS = 5


class GameError(Exception):
    """玩家操作不合法時丟出，訊息會直接顯示給前端。"""


class Game:
    # 各動作只能在對應階段執行
    ACTION_PHASE = {
        "boss": "boss",
        "exchange": "exchange",
        "uncle": "uncle",
        "bet": "bet",
        "next": "result",
    }

    def __init__(self, names):
        names = [str(n).strip() for n in names]
        if len(names) != 4:
            raise GameError("需要四位玩家")
        if any(not n for n in names):
            raise GameError("玩家名稱不能空白")
        if any(len(n) > 12 for n in names):
            raise GameError("玩家名稱最多 12 個字")
        if len(set(names)) != 4:
            raise GameError("玩家名稱不能重複")

        self.players = [
            {
                "name": name,
                "role": role,
                "chips": START_CHIPS,
                "card": 0,
                "bet": 0,
                "active": False,
                "final_score": 0,
                "boss_used": False,
                "uncle_used": False,
                "bonus": 0,
                "out": False,
            }
            for name, role in zip(names, ROLES)
        ]
        self.deck = []
        self.pot = 0
        self.round = 0
        self.phase = "boss"
        self.log = []
        self.public_card = None
        self.cur = None        # 目前輪到的玩家（換牌 / 下注階段）
        self.pending = None    # 換牌階段新抽到的牌
        self.result = None
        self.updated = time.time()
        self.start_round()

    # ------------------------------------------------------------
    # 小工具
    # ------------------------------------------------------------
    def touch(self):
        self.updated = time.time()

    def say(self, msg):
        self.log.append(msg)

    def by_role(self, role):
        return next(p for p in self.players if p["role"] == role)

    def next_index(self, after, need_chips=False):
        """回傳 after 之後第一位仍在本回合的玩家；沒有則回傳 None。"""
        for i in range(after + 1, len(self.players)):
            p = self.players[i]
            if p["out"]:
                continue
            if need_chips and p["chips"] == 0:
                continue
            return i
        return None

    @staticmethod
    def to_int(value, message):
        if isinstance(value, bool):
            raise GameError(message)
        try:
            return int(value)
        except (TypeError, ValueError):
            raise GameError(message)

    # ------------------------------------------------------------
    # 回合流程
    # ------------------------------------------------------------
    def start_round(self):
        self.round += 1
        self.log = []
        self.result = None
        self.public_card = None
        self.pending = None
        self.cur = None

        # 每回合所有牌都會回到牌組，所以直接重洗一副新牌
        self.deck = list(range(1, 21))
        random.shuffle(self.deck)

        for p in self.players:
            p.update(card=0, bet=0, active=False, final_score=0, bonus=0, out=False)

        boss = self.by_role("老大")
        if self.round == TOTAL_ROUNDS:
            self.say("第九回合不能使用角色技能。")
            self.deal()
        elif boss["boss_used"]:
            self.say("老大已經使用過技能。")
            self.deal()
        else:
            self.phase = "boss"

    def deal(self):
        for p in self.players:
            p["card"] = 0 if p["out"] else self.deck.pop()
        self.public_card = self.deck.pop()

        for p in self.players:
            if p["out"]:
                self.say(f"{p['name']} 本回合退出，不參與發牌。")
        self.say(f"公共牌：{self.public_card}")

        self.phase = "exchange"
        self.cur = self.next_index(-1)
        self.pending = self.deck.pop()

    def enter_uncle(self):
        uncle = self.by_role("大伯")
        if self.round == TOTAL_ROUNDS:
            self.say("第九回合不能使用角色技能。")
        elif uncle["out"]:
            self.say("大伯本回合退出，不能使用技能。")
        elif uncle["uncle_used"]:
            self.say("大伯已經使用過技能。")
        else:
            self.phase = "uncle"
            return
        self.enter_bet()

    def enter_bet(self):
        add = 2 if self.round == TOTAL_ROUNDS else 1
        self.pot += add
        self.say(f"本回合固定公共點數 +{add}。")

        for p in self.players:
            if not p["out"] and p["chips"] == 0:
                self.say(f"{p['name']} 沒有剩餘點數，本回合無法參與。")

        self.phase = "bet"
        self.cur = self.next_index(-1, need_chips=True)
        if self.cur is None:
            self.resolve()

    def resolve(self):
        """計算勝負並分配公共點數。"""
        active = [p for p in self.players if p["active"] and not p["out"]]
        res = {"no_one": False, "scores": [], "winners": [], "share": 0, "remaining": 0}

        if not active:
            res["no_one"] = True
            self.say("本回合無人參與計分，無人獲勝。")
            if self.round == TOTAL_ROUNDS:
                self.say("最後一回合結束，公共點數作廢。")
                self.pot = 0
            res["remaining"] = self.pot
        else:
            smallest = min(p["card"] + p["bonus"] for p in active)

            for p in active:
                base = p["card"] + p["bonus"]
                got = base == smallest
                p["final_score"] = base + (self.public_card if got else 0)
                res["scores"].append(
                    {
                        "name": p["name"],
                        "role": p["role"],
                        "card": p["card"],
                        "bonus": p["bonus"],
                        "got_public": got,
                        "final": p["final_score"],
                    }
                )
                if got:
                    self.say(f"{p['name']} 取得公共牌 {self.public_card}！")

            top = max(p["final_score"] for p in active)
            winners = [p for p in active if p["final_score"] == top]
            share, remaining = divmod(self.pot, len(winners))
            for w in winners:
                w["chips"] += share

            if self.round == TOTAL_ROUNDS:
                if remaining:
                    self.say("最後一回合，剩餘公共點數作廢。")
                remaining = 0

            self.pot = remaining
            res["winners"] = [w["name"] for w in winners]
            res["share"] = share
            res["remaining"] = remaining

        self.result = res
        self.phase = "result"
        self.cur = None

    # ------------------------------------------------------------
    # 玩家動作
    # ------------------------------------------------------------
    def act(self, data):
        self.touch()
        action = data.get("action")
        if action not in self.ACTION_PHASE:
            raise GameError("未知的操作")
        if self.phase != self.ACTION_PHASE[action]:
            raise GameError("現在不能執行這個操作")
        getattr(self, "_do_" + action)(data)

    def _do_boss(self, data):
        boss = self.by_role("老大")
        if data.get("use"):
            t = self.to_int(data.get("target"), "請選擇要踢出的玩家")
            if not 0 <= t < len(self.players):
                raise GameError("沒有這位玩家")
            target = self.players[t]
            if target is boss:
                raise GameError("老大不能踢出自己")
            target["out"] = True
            boss["boss_used"] = True
            self.say(f"老大 {boss['name']} 使用技能，{target['name']} 本回合退出！")
        else:
            self.say("老大選擇不使用技能。")
        self.deal()

    def _do_exchange(self, data):
        p = self.players[self.cur]
        if data.get("swap"):
            old = p["card"]
            p["card"] = self.pending
            self.deck.append(old)
            self.say(f"{p['name']} 換牌：{old} → {p['card']}")
        else:
            self.deck.append(self.pending)
            self.say(f"{p['name']} 保留手牌 {p['card']}")
        random.shuffle(self.deck)
        self.pending = None

        nxt = self.next_index(self.cur)
        if nxt is None:
            self.cur = None
            self.enter_uncle()
        else:
            self.cur = nxt
            self.pending = self.deck.pop()

    def _do_uncle(self, data):
        uncle = self.by_role("大伯")
        if data.get("use"):
            uncle["bonus"] = UNCLE_BONUS
            uncle["uncle_used"] = True
            self.say(
                f"大伯 {uncle['name']} 使用技能，手牌 {uncle['card']} → "
                f"{uncle['card'] + UNCLE_BONUS}"
            )
        else:
            self.say("大伯選擇不使用技能。")
        self.enter_bet()

    def _do_bet(self, data):
        p = self.players[self.cur]
        amount = self.to_int(data.get("amount"), "請輸入整數點數")
        if amount < 0:
            raise GameError("點數不能小於 0")
        if amount > p["chips"]:
            raise GameError("點數不足")

        p["chips"] -= amount
        p["bet"] = amount
        p["active"] = amount > 0
        self.pot += amount
        self.say(f"{p['name']} 投入 {amount} 點" if amount else f"{p['name']} 本回合不參與")

        nxt = self.next_index(self.cur, need_chips=True)
        if nxt is None:
            self.cur = None
            self.resolve()
        else:
            self.cur = nxt

    def _do_next(self, data):
        if self.round >= TOTAL_ROUNDS:
            self.phase = "final"
        else:
            self.start_round()

    # ------------------------------------------------------------
    # 給前端的資料
    # ------------------------------------------------------------
    def ranking(self):
        ordered = sorted(self.players, key=lambda p: p["chips"], reverse=True)
        rows, rank, prev = [], 0, None
        for i, p in enumerate(ordered, start=1):
            if p["chips"] != prev:
                rank, prev = i, p["chips"]
            rows.append({"rank": rank, "name": p["name"], "role": p["role"], "chips": p["chips"]})
        return rows

    def view(self):
        boss = self.by_role("老大")
        uncle = self.by_role("大伯")
        v = {
            "phase": self.phase,
            "round": self.round,
            "total_rounds": TOTAL_ROUNDS,
            "pot": self.pot,
            "public_card": self.public_card,
            "current": self.cur,
            "pending": self.pending,
            "log": self.log,
            "result": self.result,
            "boss_index": self.players.index(boss),
            "uncle_index": self.players.index(uncle),
            "players": [
                {
                    "index": i,
                    "name": p["name"],
                    "role": p["role"],
                    "chips": p["chips"],
                    "card": p["card"],
                    "bet": p["bet"],
                    "out": p["out"],
                    "bonus": p["bonus"],
                    "boss_used": p["boss_used"],
                    "uncle_used": p["uncle_used"],
                }
                for i, p in enumerate(self.players)
            ],
        }
        if self.phase == "final":
            rows = self.ranking()
            v["ranking"] = rows
            v["champions"] = [r["name"] for r in rows if r["rank"] == 1]
        return v
