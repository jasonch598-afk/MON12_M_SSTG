"""項囍頭家 遊戲引擎（完整版，含十張事件卡）。
流程用 generator 寫：需要玩家決定時 yield 一個 prompt，
前端回傳選項編號後以 send() 繼續。"""
import random

ROLES = ["老大", "大伯", "小三", "孫女"]

EVENTS = [
    (1, "阿嬤的零用錢", "慈愛恩賜", "阿嬤疼的孩子，永遠不會空手而歸。", "自動"),
    (2, "阿公的私房錢", "禁忌藏金・秘密解封", "藏了半輩子的秘密，終究要付出代價。", "主動"),
    (3, "阿公的遺願", "亡者敕令", "這是阿公最後的命令，無人能夠違抗。", "主動"),
    (4, "金湯匙", "天命之子・命運抉擇", "有些人出生的那一刻，就已經贏了。", "主動"),
    (5, "懸崖勒馬", "逆轉因果・悔棋之權", "只要結局尚未揭曉，命運就能改寫。", "主動"),
    (6, "呼叫律師", "法眼洞悉", "在法律的面前，你的秘密無所遁形。", "主動"),
    (7, "血脈壓制", "宗族禁令・血脈封印", "以家族之名，封印你的權力！", "主動"),
    (8, "阿公保庇", "祖靈庇護・萬法不侵", "列祖列宗在上，誰敢動我！", "主動"),
    (9, "阿嬤的偏心", "慈悲天秤・半劫消災", "就算全世界都不站在你這邊，阿嬤也會。", "被動"),
    (10, "我還活著", "不滅血脈・絕境重生", "想讓我退出這場家產之爭？還太早了！", "被動"),
]


class Game:
    def __init__(self, names, bots=()):
        self.players = [
            dict(i=i, name=n, role=r, chips=5, card=0, bet=0, score=0, active=False,
                 out=False, bonus=0, force=False, nox=False, used=False,
                 cards=[], start=5, loss=0, reveal=False, skip=False, prot=False, seal=False)
            for i, (n, r) in enumerate(zip(names, ROLES))
        ]
        keys = ("id", "name", "skill", "dialogue", "type")
        self.events = [dict(zip(keys, e)) for e in EVENTS]
        random.shuffle(self.events)
        self.pot = self.round = self.pid = 0
        self.logs, self.prompt, self.over = [], None, False
        self.bots = set(bots)  # 由電腦操作的座位
        self._gen = self._run()
        self._step(None)

    # ---------- 對外介面 ----------
    def act(self, choice):
        ok = (self.prompt and isinstance(choice, int)
              and 0 <= choice < len(self.prompt["options"]))
        if ok:
            self._step(choice)
        return bool(ok)

    def view(self, seat=None):
        pr = self.prompt
        mine = pr if pr and pr["who"] == seat else None
        return dict(
            round=self.round, pot=self.pot, over=self.over,
            logs=self.logs[-80:],
            prompt=mine and dict(text=mine["text"], options=mine["options"]),
            turn=pr["who"] if pr else None,
            waiting=self.players[pr["who"]]["name"] if pr and not mine else None,
            players=[dict(name=p["name"], role=p["role"], chips=p["chips"], out=p["out"],
                          bot=p["i"] in self.bots,
                          cards=[f"{c['name']}（{c['type']}）" for c in p["cards"]])
                     for p in self.players])

    # ---------- 內部工具 ----------
    def _step(self, choice):
        """推進遊戲；遇到電腦的決定就自動回答，直到輪到真人或結束。"""
        while True:
            try:
                self.prompt = self._gen.send(choice)
            except StopIteration:
                self.prompt, self.over = None, True
                return
            if self.prompt["who"] not in self.bots:
                return
            choice = self._bot(self.prompt)

    def _bot(self, pr):
        n, kind = len(pr["options"]), pr.get("kind")
        if kind == "bet":                      # 通常投入 1～3 點
            return min(n - 1, random.choice([0, 1, 1, 2, 2, 3]))
        if kind == "swap":                     # 新牌比較小才換
            return int(pr["data"][1] < pr["data"][0])
        return random.randrange(n)

    def takeover(self, seat):
        """玩家掉線時改由電腦接手。"""
        if seat in self.bots:
            return
        self.bots.add(seat)
        if self.prompt and self.prompt["who"] == seat:
            self._step(self._bot(self.prompt))

    def _log(self, msg):
        self.logs.append(msg)

    def _ask(self, p, text, options, kind=None, data=None):
        return (yield {"who": p["i"], "text": text, "options": options, "kind": kind, "data": data})

    def _pick(self, p, text, cands):
        i = yield from self._ask(p, text, [f"{c['name']}（{c['role']}）" for c in cands])
        return cands[i]

    def _targets(self, p):
        """可被指定的對象：不是自己、沒退出、沒有祖靈庇護。"""
        return [t for t in self.players if t is not p and not t["out"] and not t["prot"]]

    def _use(self, p, r, text):
        """角色技能：第9回合、退出、已用過、被封印都不能用。"""
        if r == 9 or p["out"] or p["used"] or p["seal"]:
            return False
        c = yield from self._ask(p, text, ["不使用技能", "使用技能"])
        return c == 1

    def _find(self, p, cid):
        return next((c for c in p["cards"] if c["id"] == cid), None)

    def _fire(self, p, c):
        p["cards"].remove(c)
        self._log(f"【事件卡】{p['name']} 發動「{c['name']}」・{c['skill']}：「{c['dialogue']}」")

    def _want(self, p, c, effect):
        a = yield from self._ask(p, f"事件卡「{c['name']}」：{effect}", ["暫時保留", "使用事件卡"])
        return a == 1

    def _passive(self, compensate):
        for p in self.players:
            c = self._find(p, 9)
            if c and compensate and p["loss"] // 2 > 0:
                back = p["loss"] // 2
                self._fire(p, c)
                p["chips"] += back
                self._log(f"{p['name']} 原始損失 {p['loss']} 點，系統補回 {back} 點")
            c = self._find(p, 10)
            if c and p["chips"] == 0:
                self._fire(p, c)
                p["chips"] = 5
                self._log(f"{p['name']} 成功復活，籌碼恢復為 5 點")

    def _settle(self, r, public):
        act = [p for p in self.players if p["active"]]
        self._log("── 結算 ──")
        if not act:
            self._log("無人參與，獎池作廢" if r == 9 else "無人參與，獎池留到下一回合")
            return
        forced = next((p for p in act if p["force"]), None)
        low = min(p["card"] + p["bonus"] for p in act)
        for p in act:
            s = p["card"] + p["bonus"]
            got = (p is forced) if forced else (s == low)
            p["score"] = s + (public if got else 0)
            self._log(f"{p['name']}（{p['role']}）投入 {p['bet']}，手牌 {s}"
                      + (f" ＋公共牌 {public}" if got else "") + f" ＝ {p['score']}")
        best = max(p["score"] for p in act)
        winners = [p for p in act if p["score"] == best]
        if r == 2:
            self.pot *= 2
            self._log(f"第2回合獎池加倍為 {self.pot}")
        share, rest = divmod(self.pot, len(winners))
        for w in winners:
            w["chips"] += share
        self.pot = 0 if r == 9 else rest
        self._log(f"{'、'.join(w['name'] for w in winners)} 獲勝，各得 {share} 點"
                  + (f"（剩 {rest} 點留到下回合）" if rest and r != 9 else ""))

    # ---------- 主流程 ----------
    def _run(self):
        P = self.players
        boss, uncle, mis, gd = P
        for r in range(1, 10):
            self.round = r
            self._log(f"══ 第 {r} 回合 ══")
            deck = random.sample(range(1, 21), 20)

            # 回合初始化
            for p in P:
                skipped = p["skip"]
                p.update(start=p["chips"], loss=0, prot=False, seal=False, card=0, bet=0,
                         active=False, bonus=0, force=False, nox=False,
                         out=skipped or p["chips"] == 0, skip=False)
                if p["chips"] == 0:
                    self._log(f"{p['name']} 已破產，退出本回合")
                elif skipped:
                    self._log(f"{p['name']} 受到阿公遺願影響，本回合退出")
            if r in (7, 8):
                for p in P:
                    if any(c["id"] in (2, 3) for c in p["cards"]):
                        self._log(f"提醒：{p['name']} 的阿公私房錢／遺願第9回合不能用，"
                                  + ("還有兩次機會" if r == 7 else "這是最後機會"))

            # 阿公保庇
            for p in P:
                c = self._find(p, 8)
                if c and not p["out"] and (yield from self._want(p, c, "本回合免疫其他玩家與回合事件的負面效果")):
                    self._fire(p, c)
                    p["prot"] = True
            # 血脈壓制
            for p in P:
                c = self._find(p, 7)
                if not c or p["out"] or p["seal"]:
                    continue
                ts = self._targets(p)
                if ts and (yield from self._want(p, c, "封印一名玩家本回合的角色技能與主動事件卡")):
                    t = yield from self._pick(p, "要封印誰？", ts)
                    self._fire(p, c)
                    t["seal"] = True
                    self._log(f"{t['name']} 受到血脈封印")

            # 特殊回合
            notes = {2: "獎池結算時加倍", 4: "籌碼最多者不能換牌", 7: "每人可換牌兩次",
                     9: "系統固定投入2點，角色不能用技能"}
            if r in notes:
                self._log(f"第{r}回合特殊規則：{notes[r]}")
            if r == 4:
                live = [p for p in P if not p["out"]]
                top = max((p["chips"] for p in live), default=0)
                for p in live:
                    if p["chips"] == top and not p["prot"]:
                        p["nox"] = True
                        self._log(f"{p['name']} 籌碼最多（{top} 點），本回合不能換牌")

            # 老大：指定一人退出
            if (yield from self._use(boss, r, "老大技能：指定一名玩家退出本回合")):
                ts = self._targets(boss)
                if ts:
                    t = yield from self._pick(boss, "要讓誰退出本回合？", ts)
                    t["out"] = boss["used"] = True
                    self._log(f"老大 {boss['name']} 發動技能，{t['name']} 本回合退出")

            # 發牌（金湯匙：抽兩張選一張）
            for p in P:
                if p["out"]:
                    continue
                c = self._find(p, 4)
                if c and not p["seal"] and (yield from self._want(p, c, "初始發牌抽兩張，選其中一張")):
                    self._fire(p, c)
                    a, b = deck.pop(), deck.pop()
                    k = yield from self._ask(p, f"抽到 {a} 與 {b}，保留哪一張？", [f"保留 {a}", f"保留 {b}"])
                    p["card"] = (a, b)[k]
                else:
                    p["card"] = deck.pop()
            public = deck.pop()
            self._log(f"公共牌：{public}")
            for p in P:  # 阿公私房錢的代價
                if p["reveal"]:
                    self._log(f"私房錢的代價：{p['name']} 公開初始手牌 {p['card']}" if not p["out"]
                              else f"{p['name']} 本回合退出，不用公開手牌")
                    p["reveal"] = False

            # 換牌
            discard = []
            for k in range(2 if r == 7 else 1):
                if k:
                    deck += discard
                    discard = []
                    random.shuffle(deck)
                    self._log("第一次換牌的棄牌已放回牌組")
                for p in P:
                    if p["out"]:
                        continue
                    if p["nox"]:
                        yield from self._ask(p, f"你受到回合限制，不能換牌。你的手牌是 {p['card']}", ["確認"])
                        continue
                    if not deck:
                        continue
                    new = deck.pop()
                    c = yield from self._ask(
                        p, f"你的手牌是 {p['card']}，新抽到 {new}。", ["保留原牌", "換成新牌"], "swap", [p["card"], new])
                    if c == 1:
                        discard.append(p["card"])
                        p["card"] = new
                    else:
                        discard.append(new)

            # 大伯：確定手牌後 +5
            if (yield from self._use(uncle, r, f"大伯技能：手牌是 {uncle['card']}，要增加5點嗎？")):
                uncle["bonus"] = 5
                uncle["used"] = True
                self._log(f"大伯 {uncle['name']} 發動技能")

            # 小三：與一名玩家交換手牌
            if (yield from self._use(mis, r, f"小三技能：手牌是 {mis['card']}，要和別人交換嗎？")):
                ts = self._targets(mis)
                if ts:
                    t = yield from self._pick(mis, "選擇交換對象（看不到對方手牌）", ts)
                    mis["card"], t["card"] = t["card"], mis["card"]
                    mis["used"] = True
                    self._log(f"小三 {mis['name']} 發動技能，與 {t['name']} 交換了手牌")
                    yield from self._ask(mis, f"交換完成，你現在的手牌是 {mis['card']}", ["確認"])

            # 呼叫律師
            for p in P:
                c = self._find(p, 6)
                if not c or p["out"] or p["seal"]:
                    continue
                ts = self._targets(p)
                if ts and (yield from self._want(p, c, "查看一名其他玩家的最終手牌")):
                    t = yield from self._pick(p, "要調查誰？", ts)
                    self._fire(p, c)
                    yield from self._ask(
                        p, f"{t['name']} 的手牌 {t['card']}，技能加成 {t['bonus']}，"
                           f"實際 {t['card'] + t['bonus']}（只有你看得到）", ["確認"])

            # 投入點數
            self.pot += 2 if r == 9 else 1
            for p in P:
                if p["out"]:
                    continue
                c = yield from self._ask(
                    p, f"你的手牌 {p['card'] + p['bonus']}，持有 {p['chips']} 點，要投入多少？",
                    [f"投入 {n}" for n in range(p["chips"] + 1)], "bet")
                p["chips"] -= c
                p["bet"], p["active"] = c, c > 0
                self.pot += c
                self._log(f"{p['name']} {'參與本回合' if c else '不參與'}")

            # 懸崖勒馬：取消投入
            for p in P:
                c = self._find(p, 5)
                if c and p["active"] and not p["out"] and not p["seal"] \
                        and (yield from self._want(p, c, "取消本回合投入，退還所有投入點數")):
                    self._fire(p, c)
                    self.pot -= p["bet"]
                    p["chips"] += p["bet"]
                    p["bet"], p["active"] = 0, False
                    self._log(f"{p['name']} 取消投入並取回點數")

            # 孫女：直接取得公共牌
            if gd["active"] and (yield from self._use(gd, r, "孫女技能：直接取得公共牌")):
                gd["force"] = gd["used"] = True
                self._log(f"孫女 {gd['name']} 發動技能")

            # 結算與事件卡
            self._settle(r, public)
            for p in P:
                p["loss"] = max(0, p["start"] - p["chips"])
            self._passive(True)
            if r < 9:
                el = [p for p in P if p["active"] and not p["out"] and p["start"] > 0]
                if el:
                    low = min(p["chips"] for p in el)
                    for p in el:
                        if p["chips"] == low and self.events:
                            c = self.events.pop()
                            p["cards"].append(c)
                            self._log(f"{p['name']} 抽到事件卡「{c['name']}」（{c['type']}）")
            for p in P:
                c = self._find(p, 1)
                if c:
                    self._fire(p, c)
                    p["chips"] += 1
            self._passive(False)
            if r < 9:
                for p in P:
                    if p["out"] or p["seal"]:
                        continue
                    c = self._find(p, 2)
                    if c and (yield from self._want(p, c, "立即獲得2點，但下一回合必須公開手牌")):
                        self._fire(p, c)
                        p["chips"] += 2
                        p["reveal"] = True
                    c = self._find(p, 3)
                    if c and (yield from self._want(p, c, "立即獲得2點，但必須退出下一回合")):
                        self._fire(p, c)
                        p["chips"] += 2
                        p["skip"] = True
            for p in P:
                if p["chips"] == 0 and p["start"] > 0:
                    self._log(f"{p['name']} 失去所有籌碼，退出剩餘回合")

        self._log("══ 遊戲結束 ══")
        for p in sorted(P, key=lambda p: -p["chips"]):
            self._log(f"{p['name']}（{p['role']}）：{p['chips']} 點")
        top = max(p["chips"] for p in P)
        self._log("最終獲勝：" + "、".join(p["name"] for p in P if p["chips"] == top))
