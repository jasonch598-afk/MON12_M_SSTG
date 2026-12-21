
import random


# =================================
# 顯示遊戲規則
# =================================

def show_rules():
    print("================================")
    print("       歡迎來到《項囍頭家》！")
    print("================================")
    print("遊戲共有四位玩家，總共進行九回合。")
    print("每位玩家可以自行分配遊戲點數。")
    print("每回合會有一張公共牌。")
    print("有投入點數的玩家中，手牌最小者取得公共牌。")
    print("最終點數最高者獲勝。")
    print("平手時平分公共點數。")
    print("老大可以在發牌前指定一名玩家退出本回合。")
    print("老大的技能一局只能使用一次。")
    print("大伯可以在確定最後手牌後，選擇讓自己的手牌增加5點。")
    print("大伯加成後的手牌點數可以超過20點。")
    print("大伯的技能一局只能使用一次。")
    print("================================")


# =================================
# 建立玩家
# =================================

def create_players():

    players = []

    roles = ["老大", "大伯", "小三", "孫女"]

    for i in range(4):

        name = input(f"請輸入第{i+1}位玩家名稱：")

        player = {
            "name": name,
            "role": roles[i],
            "chips": 5,
            "card": 0,
            "bet": 0,
            "active": False,
            "final_score": 0,
            "boss_skill_used": False,
            "uncle_skill_used": False,
            "skill_bonus": 0,
            "out_this_round": False
        }

        players.append(player)

        print(name, "的角色是：", roles[i])

    return players


# =================================
# 老大的角色技能
# =================================

def boss_skill(players, round_number):

    # 每回合開始時恢復所有玩家的參與資格
    for player in players:
        player["out_this_round"] = False

    # 找出老大
    for player in players:
        if player["role"] == "老大":
            boss = player
            break

    print("\n========== 老大技能 ==========")

    # 第九回合不能使用技能
    if round_number == 9:
        print("第九回合不能使用角色技能！")
        return

    # 確認技能是否已經使用過
    if boss["boss_skill_used"]:
        print("老大已經使用過技能！")
        return

    # 詢問是否使用技能
    while True:

        print(boss["name"], "是否使用老大技能？")
        print("1. 使用技能")
        print("2. 不使用技能")

        choice = input("請選擇 1 或 2：")

        if choice == "1":
            break

        elif choice == "2":
            print("老大選擇不使用技能！")
            return

        else:
            print("輸入錯誤，請重新選擇！")

    # 建立可以指定退出的玩家名單
    targets = []

    print("\n請選擇要踢出本回合的玩家：")

    for player in players:

        if player["role"] != "老大":

            targets.append(player)

            print(
                len(targets),
                ".",
                player["name"],
                "（", player["role"], "）"
            )

    # 選擇退出的玩家
    while True:

        try:

            number = int(input("請輸入玩家編號："))

            if 1 <= number <= len(targets):

                target = targets[number - 1]

                target["out_this_round"] = True

                boss["boss_skill_used"] = True

                print("\n老大成功使用技能！")
                print(target["name"], "本回合遭到踢出！")

                break

            else:
                print("沒有這個編號，請重新輸入！")

        except ValueError:
            print("請輸入整數！")


# =================================
# 大伯的角色技能
# =================================

def uncle_skill(players, round_number):

    # 清除上一回合的技能加成
    for player in players:
        player["skill_bonus"] = 0

    # 找出大伯
    for player in players:
        if player["role"] == "大伯":
            uncle = player
            break

    print("\n========== 大伯技能 ==========")

    if round_number == 9:
        print("第九回合不能使用角色技能！")
        return

    if uncle["out_this_round"]:
        print("大伯本回合退出，不能使用技能！")
        return

    if uncle["uncle_skill_used"]:
        print("大伯已經使用過技能！")
        return

    print("大伯目前的手牌：", uncle["card"])

    while True:

        print("1. 使用技能，手牌增加5點")
        print("2. 不使用技能")

        choice = input("請選擇 1 或 2：")

        if choice == "1":

            uncle["skill_bonus"] = 5
            uncle["uncle_skill_used"] = True

            print("大伯成功使用技能！")
            print("加成後的手牌點數：",
                  uncle["card"] + uncle["skill_bonus"])

            break

        elif choice == "2":

            print("大伯選擇不使用技能！")
            break

        else:

            print("輸入錯誤，請重新選擇！")


# =================================
# 發牌
# =================================

def deal_cards(players, deck):

    for player in players:

        if player["out_this_round"]:
            player["card"] = 0

        else:
            player["card"] = deck.pop()

    # 放置公共牌
    public_card = deck.pop()

    print("\n========== 發牌結果 ==========")

    for player in players:

        if player["out_this_round"]:
            print(player["name"], "本回合退出，不參與發牌！")

        else:
            print(player["name"], "的手牌：", player["card"])

    print("公共牌：", public_card)

    return public_card


# =================================
# 玩家抽第二張牌並決定是否換牌
# =================================

def exchange_cards(players, deck):

    print("\n========== 玩家換牌 ==========")

    for player in players:

        # 跳過退出的玩家
        if player["out_this_round"]:
            continue

        print("\n", player["name"])
        print("原本的手牌：", player["card"])

        if len(deck) == 0:
            print("牌組沒有剩餘的牌！")
            break

        new_card = deck.pop()

        print("新抽到的牌：", new_card)
        print("1. 保留原本的牌")
        print("2. 使用新抽到的牌")

        while True:

            choice = input("請選擇 1 或 2：")

            if choice == "1":

                deck.append(new_card)
                random.shuffle(deck)

                print("保留原本的手牌！")
                break

            elif choice == "2":

                old_card = player["card"]
                player["card"] = new_card

                deck.append(old_card)
                random.shuffle(deck)

                print("已更換手牌！")
                break

            else:

                print("輸入錯誤，請輸入 1 或 2！")

    print("\n========== 最後手牌 ==========")

    for player in players:

        if player["out_this_round"]:
            print(player["name"], "本回合退出！")

        else:
            print(player["name"], "的手牌：", player["card"])


# =================================
# 玩家分配遊戲點數
# =================================

def betting(players, pot, round_number):

    if round_number == 9:
        pot += 2
    else:
        pot += 1

    print("\n========== 點數分配 ==========")
    print("本回合固定公共點數已加入。")

    for player in players:

        player["bet"] = 0
        player["active"] = False
        player["final_score"] = 0

        # 退出的玩家不需要投入點數
        if player["out_this_round"]:
            print(player["name"], "本回合退出，不參與點數分配！")
            continue

        print("\n", player["name"])
        print("目前遊戲點數：", player["chips"])

        if player["chips"] == 0:
            print("沒有剩餘遊戲點數！")
            continue

        while True:

            try:

                amount = int(input("請輸入投入的遊戲點數（0代表不參與）："))

                if amount < 0:

                    print("點數不能小於 0！")

                elif amount > player["chips"]:

                    print("點數不足，請重新輸入！")

                else:

                    player["chips"] -= amount
                    player["bet"] = amount
                    player["active"] = amount > 0

                    pot += amount

                    if amount == 0:
                        print("本回合選擇不參與！")
                    else:
                        print("點數分配完成！")

                    break

            except ValueError:

                print("請輸入整數！")

    print("\n目前公共點數：", pot)

    return pot


# =================================
# 計算勝負及分配公共點數
# =================================

def calculate_winner(players, public_card, pot, round_number):

    active_players = []

    for player in players:

        if player["active"] and not player["out_this_round"]:
            active_players.append(player)

    if len(active_players) == 0:

        print("\n本回合無人參與計分，無人獲勝。")

        if round_number == 9:
            print("最後一回合結束，公共點數作廢。")
            return 0

        return pot

    smallest_card = min(
    player["card"] + player["skill_bonus"]
    for player in active_players
    )

    print("\n========== 勝負計算 ==========")

    for player in active_players:

        player["final_score"] = player["card"] + player["skill_bonus"]

        if player["final_score"] == smallest_card:

            player["final_score"] += public_card
            print(player["name"], "取得公共牌！")

        print(
            player["name"],
            "最終點數：",
            player["final_score"]
        )

    highest_score = max(
        player["final_score"] for player in active_players
    )

    winners = []

    for player in active_players:

        if player["final_score"] == highest_score:
            winners.append(player)

    print("\n========== 本回合結果 ==========")

    for player in winners:
        print(player["name"], "獲勝！")

    share = pot // len(winners)
    remaining = pot % len(winners)

    for player in winners:
        player["chips"] += share

    if round_number == 9:
        remaining = 0
        print("最後一回合，剩餘公共點數作廢！")

    print("\n每位獲勝者獲得：", share, "點")
    print("保留到下一回合的公共點數：", remaining, "點")

    return remaining


# =================================
# 顯示每回合遊戲點數
# =================================

def show_chips(players):

    print("\n========== 目前遊戲點數 ==========")

    for player in players:

        print(
            player["name"],
            "（", player["role"], "）",
            "：",
            player["chips"],
            "點"
        )


# =================================
# 最終結果
# =================================

def final_result(players):

    print("\n================================")
    print("          九回合遊戲結束")
    print("================================")

    players.sort(
        key=lambda p: p["chips"],
        reverse=True
    )

    print("\n========== 最終點數排名 ==========")

    for i, player in enumerate(players):

        print(
            "第", i + 1, "名：",
            player["name"],
            "（", player["chips"], "點）"
        )

    top = players[0]["chips"]
    champions = [p["name"] for p in players if p["chips"] == top]
    print("\n最終獲勝者：", "、".join(champions))


# =================================
# 正式遊戲主程式
# =================================

def main():

    show_rules()

    players = create_players()

    deck = list(range(1, 21))
    random.shuffle(deck)

    pot = 0

    # 進行九回合
    for round_number in range(1, 10):

        print("\n\n")
        print("================================")
        print("          第", round_number, "回合")
        print("================================")

        print("目前公共點數：", pot)

        random.shuffle(deck)

        # 老大決定是否使用技能
        boss_skill(players, round_number)

        # 發牌
        public_card = deal_cards(players, deck)

        # 換牌
        exchange_cards(players, deck)
        
        # 大伯決定是否使用技能
        uncle_skill(players, round_number)

        # 分配遊戲點數
        pot = betting(players, pot, round_number)

        # 計算勝負
        pot = calculate_winner(
            players,
            public_card,
            pot,
            round_number
        )

        # 顯示本回合結果
        show_chips(players)

        # 將實際使用的牌放回牌組
        for player in players:

            if player["card"] != 0:
                deck.append(player["card"])

            player["card"] = 0

        deck.append(public_card)

        random.shuffle(deck)

    final_result(players)


# =================================
# 執行遊戲
# =================================

if __name__ == "__main__":
    main()
