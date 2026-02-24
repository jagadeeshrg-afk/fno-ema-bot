# 🚀 Deploy F&O EMA Bot to Railway (Free, 24/7)

Follow these exact steps — takes about 10 minutes.

---

## STEP 1 — Create a GitHub Account (if you don't have one)
👉 https://github.com/signup  
It's free. Use your email and create a password.

---

## STEP 2 — Upload Your Bot Files to GitHub

1. Go to https://github.com/new
2. Fill in:
   - **Repository name:** `fno-ema-bot`
   - Select **Private** (so your token is safe)
   - Click **Create repository**

3. On the next page, click **"uploading an existing file"** link

4. Drag and drop ALL 5 files from this folder:
   - `fno_ema_bot.py`
   - `requirements.txt`
   - `Procfile`
   - `runtime.txt`
   - `railway.json`

5. Scroll down → Click **"Commit changes"**

✅ Your code is now on GitHub.

---

## STEP 3 — Create Railway Account

1. Go to https://railway.app
2. Click **"Login"** → **"Login with GitHub"**
3. Authorize Railway to access your GitHub

✅ Free plan gives you $5 credit/month (enough to run this bot 24/7).

---

## STEP 4 — Deploy the Bot

1. On Railway dashboard → Click **"New Project"**
2. Select **"Deploy from GitHub repo"**
3. Select **`fno-ema-bot`** (your repo)
4. Railway will automatically detect and start deploying

---

## STEP 5 — Add Your Bot Token (IMPORTANT!)

The bot won't work until you add your token:

1. Click on your project in Railway
2. Click on the **service** (the box that appeared)
3. Click **"Variables"** tab
4. Click **"New Variable"**
5. Set:
   - **Key:**   `TELEGRAM_BOT_TOKEN`
   - **Value:**  `your_token_from_botfather`
6. Click **Add** → Railway will **automatically restart** the bot

---

## STEP 6 — Verify It's Running

1. Click **"Deployments"** tab in Railway
2. Click the latest deployment
3. Click **"View Logs"**
4. You should see:

```
🤖 NSE F&O EMA Bot started — tracking 195 symbols
📡 Scan interval: every 300 seconds (market hours only)
☁️  Running in cloud mode — 24/7
```

5. Open Telegram → find your bot → send `/start`
6. You should get the welcome message ✅

---

## How to Get Your Bot Token (BotFather)

If you haven't created a bot yet:

1. Open Telegram → search **@BotFather**
2. Send `/newbot`
3. Enter a name: e.g. `My FnO Alerts`
4. Enter a username: e.g. `myfnoalerts_bot` (must end in `_bot`)
5. BotFather will give you a token like:
   ```
   110201543:AAHdqTcvCH1vGWJxfSeofSz9-KbRGxk4EpY
   ```
6. Copy this — it's your `TELEGRAM_BOT_TOKEN`

---

## Monitoring & Logs

- **View live logs:** Railway → Your project → Deployments → View Logs
- **Heartbeat log** appears every 30 minutes:
  ```
  💓 Heartbeat — 14 Mar 2025 10:30 IST | subscribed chats: 1 | tracked: 195 symbols
  ```
- **Crossover log** when alert fires:
  ```
  ⚡ RELIANCE → BULLISH
  ⚡ TATASTEEL → BEARISH
  ```

---

## Restart / Update the Bot

To update code:
1. Edit files on GitHub (click the file → pencil icon → edit → commit)
2. Railway **auto-deploys** within 1-2 minutes

To restart manually:
- Railway → Your project → Deployments → **"Redeploy"**

---

## Cost

| Plan | Price | Hours/month | Enough? |
|---|---|---|---|
| Railway Free | $0 | ~500 hrs free credit | ✅ Yes (bot uses ~$2-3/month) |
| Railway Hobby | $5/month | Unlimited | ✅ Best option |

The bot uses minimal CPU (only active during market hours scan), so the free tier is typically sufficient.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Bot not responding | Check token in Variables tab |
| "No module named X" error | Check requirements.txt was uploaded |
| Deployment failed | Check Logs tab for error details |
| No alerts during market hours | Normal — only fires on actual crossovers |
| Bot stopped after a day | Railway free tier — upgrade to Hobby ($5/mo) |
