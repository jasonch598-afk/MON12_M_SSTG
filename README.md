# 項囍頭家

前端：`static/index.html`　後端：Flask（`app.py` + `game.py`）

## 本機執行
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                    # 開啟 http://localhost:5000
```

## 部署到 Render
1. 把整個資料夾推到 GitHub：
   ```bash
   git init
   git add .
   git commit -m "init"
   git branch -M main
   git remote add origin https://github.com/<你的帳號>/<repo名稱>.git
   git push -u origin main
   ```
2. Render → New → Web Service → 選這個 repo。
   專案內有 `render.yaml`，會自動帶入設定；手動設定的話：
   - Build Command：`pip install -r requirements.txt`
   - Start Command：`gunicorn app:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT`
3. 部署完成後開啟 Render 給的網址即可。

## 注意
- 遊戲狀態存在記憶體：**一定要 `--workers 1`**。
- Render 免費方案閒置會休眠、重啟後進行中的遊戲會消失（畫面會提示重新開始）。
