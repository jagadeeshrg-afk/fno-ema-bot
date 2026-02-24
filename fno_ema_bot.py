"""
╔══════════════════════════════════════════════════════════════════════╗
║   Telegram Bot: NSE F&O EMA Crossover Tracker                       ║
║   • Tracks ALL NSE F&O stocks + Nifty50 + Sensex                    ║
║   • 5 EMA / 20 EMA crossover on 5-minute timeframe                  ║
║   • Sends chart image with alert on every crossover                  ║
║   • /watchlist to manage personal stock filters                      ║
║   • Cloud-ready: Railway / Render / VPS 24/7                        ║
╚══════════════════════════════════════════════════════════════════════╝
"""

import os
import asyncio
import logging
import tempfile
import signal
import sys
from datetime import datetime
from collections import defaultdict

import pytz
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)
from telegram.constants import ParseMode

# ══════════════════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════════════════
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

EMA_SHORT           = 5
EMA_LONG            = 20
INTERVAL            = "5m"
IST                 = pytz.timezone("Asia/Kolkata")
MARKET_OPEN         = (9, 15)
MARKET_CLOSE        = (15, 30)
CHECK_EVERY_SECONDS = 300          # scan every 5 minutes
BATCH_DELAY         = 0.3          # seconds between yfinance calls (rate-limit)

# ══════════════════════════════════════════════════════════════════════
#  ALL NSE F&O SYMBOLS  (Yahoo Finance suffix = .NS)
# ══════════════════════════════════════════════════════════════════════
FNO_STOCKS = {
    # ── Indices ─────────────────────────────────────────────────────
    "Nifty50":      "^NSEI",
    "Sensex":       "^BSESN",
    "BankNifty":    "^NSEBANK",

    # ── A ────────────────────────────────────────────────────────────
    "ABB":          "ABB.NS",
    "ABBOTINDIA":   "ABBOTINDIA.NS",
    "ABCAPITAL":    "ABCAPITAL.NS",
    "ABFRL":        "ABFRL.NS",
    "ACC":          "ACC.NS",
    "ADANIENT":     "ADANIENT.NS",
    "ADANIPORTS":   "ADANIPORTS.NS",
    "ALKEM":        "ALKEM.NS",
    "AMBUJACEM":    "AMBUJACEM.NS",
    "APOLLOHOSP":   "APOLLOHOSP.NS",
    "APOLLOTYRE":   "APOLLOTYRE.NS",
    "ASHOKLEY":     "ASHOKLEY.NS",
    "ASIANPAINT":   "ASIANPAINT.NS",
    "ASTRAL":       "ASTRAL.NS",
    "ATUL":         "ATUL.NS",
    "AUBANK":       "AUBANK.NS",
    "AUROPHARMA":   "AUROPHARMA.NS",
    "AXISBANK":     "AXISBANK.NS",

    # ── B ────────────────────────────────────────────────────────────
    "BAJAJ-AUTO":   "BAJAJ-AUTO.NS",
    "BAJAJFINSV":   "BAJAJFINSV.NS",
    "BAJFINANCE":   "BAJFINANCE.NS",
    "BALKRISIND":   "BALKRISIND.NS",
    "BANDHANBNK":   "BANDHANBNK.NS",
    "BANKBARODA":   "BANKBARODA.NS",
    "BEL":          "BEL.NS",
    "BERGEPAINT":   "BERGEPAINT.NS",
    "BHARATFORG":   "BHARATFORG.NS",
    "BHARTIARTL":   "BHARTIARTL.NS",
    "BHEL":         "BHEL.NS",
    "BIOCON":       "BIOCON.NS",
    "BOSCHLTD":     "BOSCHLTD.NS",
    "BPCL":         "BPCL.NS",
    "BRITANNIA":    "BRITANNIA.NS",

    # ── C ────────────────────────────────────────────────────────────
    "CANBK":        "CANBK.NS",
    "CANFINHOME":   "CANFINHOME.NS",
    "CHAMBLFERT":   "CHAMBLFERT.NS",
    "CHOLAFIN":     "CHOLAFIN.NS",
    "CIPLA":        "CIPLA.NS",
    "COALINDIA":    "COALINDIA.NS",
    "COFORGE":      "COFORGE.NS",
    "COLPAL":       "COLPAL.NS",
    "CONCOR":       "CONCOR.NS",
    "COROMANDEL":   "COROMANDEL.NS",
    "CUMMINSIND":   "CUMMINSIND.NS",

    # ── D ────────────────────────────────────────────────────────────
    "DABUR":        "DABUR.NS",
    "DALBHARAT":    "DALBHARAT.NS",
    "DEEPAKNTR":    "DEEPAKNTR.NS",
    "DELTACORP":    "DELTACORP.NS",
    "DIVISLAB":     "DIVISLAB.NS",
    "DIXON":        "DIXON.NS",
    "DLF":          "DLF.NS",
    "DRREDDY":      "DRREDDY.NS",

    # ── E ────────────────────────────────────────────────────────────
    "EICHERMOT":    "EICHERMOT.NS",
    "ESCORTS":      "ESCORTS.NS",
    "EXIDEIND":     "EXIDEIND.NS",

    # ── F ────────────────────────────────────────────────────────────
    "FEDERALBNK":   "FEDERALBNK.NS",
    "FORTIS":       "FORTIS.NS",

    # ── G ────────────────────────────────────────────────────────────
    "GAIL":         "GAIL.NS",
    "GLENMARK":     "GLENMARK.NS",
    "GMRINFRA":     "GMRINFRA.NS",
    "GNFC":         "GNFC.NS",
    "GODREJCP":     "GODREJCP.NS",
    "GODREJPROP":   "GODREJPROP.NS",
    "GRANULES":     "GRANULES.NS",
    "GRASIM":       "GRASIM.NS",
    "GSPL":         "GSPL.NS",
    "GUJGASLTD":    "GUJGASLTD.NS",

    # ── H ────────────────────────────────────────────────────────────
    "HCLTECH":      "HCLTECH.NS",
    "HDFCAMC":      "HDFCAMC.NS",
    "HDFCBANK":     "HDFCBANK.NS",
    "HDFCLIFE":     "HDFCLIFE.NS",
    "HEROMOTOCO":   "HEROMOTOCO.NS",
    "HINDALCO":     "HINDALCO.NS",
    "HINDCOPPER":   "HINDCOPPER.NS",
    "HINDPETRO":    "HINDPETRO.NS",
    "HINDUNILVR":   "HINDUNILVR.NS",
    "HONAUT":       "HONAUT.NS",

    # ── I ────────────────────────────────────────────────────────────
    "IBULHSGFIN":   "IBULHSGFIN.NS",
    "ICICIBANK":    "ICICIBANK.NS",
    "ICICIGI":      "ICICIGI.NS",
    "ICICIPRULI":   "ICICIPRULI.NS",
    "IDEA":         "IDEA.NS",
    "IDFC":         "IDFC.NS",
    "IDFCFIRSTB":   "IDFCFIRSTB.NS",
    "IEX":          "IEX.NS",
    "IGL":          "IGL.NS",
    "INDHOTEL":     "INDHOTEL.NS",
    "INDIACEM":     "INDIACEM.NS",
    "INDIAMART":    "INDIAMART.NS",
    "INDIGO":       "INDIGO.NS",
    "INDUSINDBK":   "INDUSINDBK.NS",
    "INDUSTOWER":   "INDUSTOWER.NS",
    "INFY":         "INFY.NS",
    "IOC":          "IOC.NS",
    "IPCALAB":      "IPCALAB.NS",
    "IRCTC":        "IRCTC.NS",
    "ITC":          "ITC.NS",

    # ── J ────────────────────────────────────────────────────────────
    "JINDALSTEL":   "JINDALSTEL.NS",
    "JKCEMENT":     "JKCEMENT.NS",
    "JSL":          "JSL.NS",
    "JSWSTEEL":     "JSWSTEEL.NS",
    "JUBLFOOD":     "JUBLFOOD.NS",

    # ── K ────────────────────────────────────────────────────────────
    "KAJARIACER":   "KAJARIACER.NS",
    "KOTAKBANK":    "KOTAKBANK.NS",
    "KPITTECH":     "KPITTECH.NS",
    "KRBL":         "KRBL.NS",
    "KSB":          "KSB.NS",
    "KSCL":         "KSCL.NS",
    "KTKBANK":      "KTKBANK.NS",

    # ── L ────────────────────────────────────────────────────────────
    "L&TFH":        "L&TFH.NS",
    "LALPATHLAB":   "LALPATHLAB.NS",
    "LAURUSLABS":   "LAURUSLABS.NS",
    "LICHSGFIN":    "LICHSGFIN.NS",
    "LT":           "LT.NS",
    "LTIM":         "LTIM.NS",
    "LTTS":         "LTTS.NS",
    "LUPIN":        "LUPIN.NS",

    # ── M ────────────────────────────────────────────────────────────
    "M&M":          "M&M.NS",
    "M&MFIN":       "M&MFIN.NS",
    "MANAPPURAM":   "MANAPPURAM.NS",
    "MARICO":       "MARICO.NS",
    "MARUTI":       "MARUTI.NS",
    "MCDOWELL-N":   "MCDOWELL-N.NS",
    "MCX":          "MCX.NS",
    "METROPOLIS":   "METROPOLIS.NS",
    "MFSL":         "MFSL.NS",
    "MGL":          "MGL.NS",
    "MOTHERSON":    "MOTHERSON.NS",
    "MPHASIS":      "MPHASIS.NS",
    "MRF":          "MRF.NS",
    "MUTHOOTFIN":   "MUTHOOTFIN.NS",

    # ── N ────────────────────────────────────────────────────────────
    "NATIONALUM":   "NATIONALUM.NS",
    "NAUKRI":       "NAUKRI.NS",
    "NAVINFLUOR":   "NAVINFLUOR.NS",
    "NESTLEIND":    "NESTLEIND.NS",
    "NMDC":         "NMDC.NS",
    "NTPC":         "NTPC.NS",

    # ── O ────────────────────────────────────────────────────────────
    "OIL":          "OIL.NS",
    "ONGC":         "ONGC.NS",

    # ── P ────────────────────────────────────────────────────────────
    "PAGEIND":      "PAGEIND.NS",
    "PEL":          "PEL.NS",
    "PERSISTENT":   "PERSISTENT.NS",
    "PETRONET":     "PETRONET.NS",
    "PFC":          "PFC.NS",
    "PIDILITIND":   "PIDILITIND.NS",
    "PIIND":        "PIIND.NS",
    "PNB":          "PNB.NS",
    "POLYCAB":      "POLYCAB.NS",
    "POWERGRID":    "POWERGRID.NS",
    "PVRINOX":      "PVRINOX.NS",

    # ── R ────────────────────────────────────────────────────────────
    "RAMCOCEM":     "RAMCOCEM.NS",
    "RBLBANK":      "RBLBANK.NS",
    "RECLTD":       "RECLTD.NS",
    "RELIANCE":     "RELIANCE.NS",
    "ROSSARI":      "ROSSARI.NS",

    # ── S ────────────────────────────────────────────────────────────
    "SAIL":         "SAIL.NS",
    "SBICARD":      "SBICARD.NS",
    "SBILIFE":      "SBILIFE.NS",
    "SBIN":         "SBIN.NS",
    "SHREECEM":     "SHREECEM.NS",
    "SHRIRAMFIN":   "SHRIRAMFIN.NS",
    "SIEMENS":      "SIEMENS.NS",
    "SRF":          "SRF.NS",
    "STARHEALTH":   "STARHEALTH.NS",
    "SUNPHARMA":    "SUNPHARMA.NS",
    "SUNTV":        "SUNTV.NS",
    "SUPREMEIND":   "SUPREMEIND.NS",
    "SYNGENE":      "SYNGENE.NS",

    # ── T ────────────────────────────────────────────────────────────
    "TATACHEM":     "TATACHEM.NS",
    "TATACOMM":     "TATACOMM.NS",
    "TATACONSUM":   "TATACONSUM.NS",
    "TATAMOTORS":   "TATAMOTORS.NS",
    "TATAPOWER":    "TATAPOWER.NS",
    "TATASTEEL":    "TATASTEEL.NS",
    "TCS":          "TCS.NS",
    "TECHM":        "TECHM.NS",
    "TITAN":        "TITAN.NS",
    "TORNTPHARM":   "TORNTPHARM.NS",
    "TORNTPOWER":   "TORNTPOWER.NS",
    "TRENT":        "TRENT.NS",
    "TVSMOTOR":     "TVSMOTOR.NS",

    # ── U ────────────────────────────────────────────────────────────
    "UBL":          "UBL.NS",
    "ULTRACEMCO":   "ULTRACEMCO.NS",
    "UPL":          "UPL.NS",

    # ── V ────────────────────────────────────────────────────────────
    "VBL":          "VBL.NS",
    "VEDL":         "VEDL.NS",
    "VOLTAS":       "VOLTAS.NS",

    # ── W ────────────────────────────────────────────────────────────
    "WHIRLPOOL":    "WHIRLPOOL.NS",
    "WIPRO":        "WIPRO.NS",

    # ── Z ────────────────────────────────────────────────────────────
    "ZEEL":         "ZEEL.NS",
    "ZOMATO":       "ZOMATO.NS",
    "ZYDUSLIFE":    "ZYDUSLIFE.NS",
}

# Reverse lookup: ticker → name
TICKER_TO_NAME = {v: k for k, v in FNO_STOCKS.items()}

# ══════════════════════════════════════════════════════════════════════
#  LOGGING
# ══════════════════════════════════════════════════════════════════════
logging.basicConfig(
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════
#  STATE
# ══════════════════════════════════════════════════════════════════════
last_signal: dict[str, str]          = {}   # name → "bullish" | "bearish"
subscribed_chats: set[int]           = set()
# Per-user watchlist: chat_id → set of stock names (empty = ALL)
user_watchlist: dict[int, set[str]]  = defaultdict(set)


# ══════════════════════════════════════════════════════════════════════
#  MARKET HOURS
# ══════════════════════════════════════════════════════════════════════
def is_market_open() -> bool:
    now = datetime.now(IST)
    if now.weekday() >= 5:
        return False
    t = (now.hour, now.minute)
    return MARKET_OPEN <= t <= MARKET_CLOSE


# ══════════════════════════════════════════════════════════════════════
#  DATA & INDICATORS
# ══════════════════════════════════════════════════════════════════════
def fetch_ohlcv(ticker: str) -> "pd.DataFrame | None":
    try:
        df = yf.download(ticker, period="5d", interval=INTERVAL,
                         progress=False, auto_adjust=True, silence_errors=True)
        if df is None or df.empty:
            return None
        df.index = pd.to_datetime(df.index)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.dropna(inplace=True)
        return df if len(df) >= EMA_LONG + 3 else None
    except Exception as e:
        log.debug("yfinance error %s: %s", ticker, e)
        return None


def compute_emas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df[f"EMA{EMA_SHORT}"] = df["Close"].ewm(span=EMA_SHORT, adjust=False).mean()
    df[f"EMA{EMA_LONG}"]  = df["Close"].ewm(span=EMA_LONG,  adjust=False).mean()
    df["Diff"]   = df[f"EMA{EMA_SHORT}"] - df[f"EMA{EMA_LONG}"]
    df["Signal"] = np.where(df["Diff"] > 0, "bullish", "bearish")
    return df


def detect_crossover(df: pd.DataFrame) -> "str | None":
    if len(df) < 2:
        return None
    prev, curr = df["Signal"].iloc[-2], df["Signal"].iloc[-1]
    if prev == "bearish" and curr == "bullish":
        return "bullish"
    if prev == "bullish" and curr == "bearish":
        return "bearish"
    return None


# ══════════════════════════════════════════════════════════════════════
#  CHART
# ══════════════════════════════════════════════════════════════════════
def plot_chart(df: pd.DataFrame, name: str, signal: str) -> str:
    plot_df = df.tail(60).copy()
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(14, 8),
        gridspec_kw={"height_ratios": [3, 1]},
        facecolor="#0d0d0d",
    )
    fig.subplots_adjust(hspace=0.05)

    ax1.set_facecolor("#0d0d0d")
    for i, (_, row) in enumerate(plot_df.iterrows()):
        c = "#26a69a" if row["Close"] >= row["Open"] else "#ef5350"
        ax1.bar(i, abs(row["Close"] - row["Open"]),
                bottom=min(row["Open"], row["Close"]),
                color=c, width=0.6, linewidth=0)
        ax1.plot([i, i], [row["Low"], row["High"]], color=c, linewidth=0.8)

    xs = range(len(plot_df))
    ax1.plot(xs, plot_df[f"EMA{EMA_SHORT}"].values,
             color="#FFD700", linewidth=1.6, label=f"EMA {EMA_SHORT}", zorder=5)
    ax1.plot(xs, plot_df[f"EMA{EMA_LONG}"].values,
             color="#FF6B35", linewidth=1.6, label=f"EMA {EMA_LONG}", zorder=5)

    cross_y    = float(plot_df["Close"].iloc[-1])
    arrow_clr  = "#00FF88" if signal == "bullish" else "#FF4444"
    price_rng  = float(plot_df["High"].max() - plot_df["Low"].min())
    offset     = -price_rng * 0.06 if signal == "bullish" else price_rng * 0.06
    label_txt  = "▲ Bullish Crossover" if signal == "bullish" else "▼ Bearish Cross-below"
    ax1.annotate(
        f"  {label_txt}",
        xy=(len(plot_df) - 1, cross_y),
        xytext=(len(plot_df) - 1, cross_y + offset),
        fontsize=10, color=arrow_clr, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=arrow_clr, lw=1.5),
    )

    ts_str    = plot_df.index[-1].astimezone(IST).strftime("%d %b %Y  %H:%M IST")
    sig_txt   = "🟢 BULLISH CROSSOVER" if signal == "bullish" else "🔴 BEARISH CROSS-BELOW"
    title_clr = "#00FF88" if signal == "bullish" else "#FF4444"
    ax1.set_title(f"{name}  |  {sig_txt}  |  ₹{cross_y:,.2f}  |  {ts_str}",
                  color=title_clr, fontsize=11, pad=10)
    ax1.tick_params(colors="#aaaaaa", labelbottom=False)
    ax1.spines[:].set_color("#333333")
    ax1.legend(facecolor="#1a1a1a", labelcolor="white", edgecolor="#444")
    ax1.grid(color="#1e1e1e", linewidth=0.5)
    ax1.yaxis.set_label_position("right")
    ax1.yaxis.tick_right()

    ax2.set_facecolor("#0d0d0d")
    for i, (_, row) in enumerate(plot_df.iterrows()):
        c = "#26a69a" if row["Close"] >= row["Open"] else "#ef5350"
        ax2.bar(i, row["Volume"], color=c, alpha=0.7, width=0.6)
    ax2.tick_params(colors="#aaaaaa")
    ax2.spines[:].set_color("#333333")
    ax2.grid(color="#1e1e1e", linewidth=0.5)
    ax2.set_ylabel("Volume", color="#aaaaaa", fontsize=8)
    ax2.yaxis.set_label_position("right")
    ax2.yaxis.tick_right()
    step = max(1, len(plot_df) // 8)
    ax2.set_xticks(range(0, len(plot_df), step))
    ax2.set_xticklabels(
        [plot_df.index[i].astimezone(IST).strftime("%H:%M")
         for i in range(0, len(plot_df), step)],
        rotation=30, ha="right", fontsize=8, color="#aaaaaa",
    )

    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False,
                                      prefix=f"{name}_")
    plt.savefig(tmp.name, dpi=120, bbox_inches="tight", facecolor="#0d0d0d")
    plt.close(fig)
    return tmp.name


# ══════════════════════════════════════════════════════════════════════
#  SEND ALERT HELPER
# ══════════════════════════════════════════════════════════════════════
async def send_alert(bot: Bot, name: str, df: pd.DataFrame, signal: str):
    chart_path = plot_chart(df, name, signal)
    emoji     = "🟢" if signal == "bullish" else "🔴"
    direction = "crossed ABOVE" if signal == "bullish" else "crossed BELOW"
    price     = float(df["Close"].iloc[-1])
    e5        = float(df[f"EMA{EMA_SHORT}"].iloc[-1])
    e20       = float(df[f"EMA{EMA_LONG}"].iloc[-1])
    ts        = df.index[-1].astimezone(IST).strftime("%d %b %Y %H:%M IST")

    caption = (
        f"{emoji} *{name} — EMA Crossover Alert*\n\n"
        f"📊 *EMA{EMA_SHORT} {direction} EMA{EMA_LONG}*\n"
        f"💰 Price : ₹`{price:,.2f}`\n"
        f"📐 EMA{EMA_SHORT}  : `{e5:,.2f}`\n"
        f"📐 EMA{EMA_LONG} : `{e20:,.2f}`\n"
        f"⏰ Time  : `{ts}`\n"
        f"📈 TF    : 5-minute\n\n"
        f"{'📈 Bullish momentum — watch for follow-through ↑' if signal == 'bullish' else '📉 Bearish momentum — watch for follow-through ↓'}"
    )

    for chat_id in list(subscribed_chats):
        # Check user watchlist filter
        wl = user_watchlist.get(chat_id)
        if wl and name not in wl:      # user has a watchlist but stock not in it
            continue
        try:
            with open(chart_path, "rb") as img:
                await bot.send_photo(chat_id=chat_id, photo=img,
                                     caption=caption, parse_mode=ParseMode.MARKDOWN)
        except Exception as e:
            log.error("Send failed chat=%s stock=%s: %s", chat_id, name, e)

    try:
        os.unlink(chart_path)
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════
#  SCAN JOB
# ══════════════════════════════════════════════════════════════════════
async def scan_and_alert(bot: Bot):
    global last_signal
    if not subscribed_chats:
        return

    log.info("🔍 Scanning %d symbols…", len(FNO_STOCKS))
    crossovers_found = 0

    for name, ticker in FNO_STOCKS.items():
        await asyncio.sleep(BATCH_DELAY)          # gentle rate limiting
        df = fetch_ohlcv(ticker)
        if df is None:
            continue

        df     = compute_emas(df)
        signal = detect_crossover(df)

        if signal is None or last_signal.get(name) == signal:
            continue

        last_signal[name] = signal
        crossovers_found += 1
        log.info("  ⚡ %s → %s", name, signal.upper())

        try:
            await send_alert(bot, name, df, signal)
        except Exception as e:
            log.error("Alert error %s: %s", name, e)

    log.info("✅ Scan complete — %d crossover(s) found", crossovers_found)


async def scheduled_scan(context: ContextTypes.DEFAULT_TYPE):
    if not is_market_open():
        log.info("Market closed — skipping scan")
        return
    await scan_and_alert(context.bot)


# ══════════════════════════════════════════════════════════════════════
#  COMMANDS
# ══════════════════════════════════════════════════════════════════════

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    subscribed_chats.add(chat_id)
    total   = len(FNO_STOCKS)
    await update.message.reply_text(
        "✅ *NSE F\\&O EMA Crossover Bot — Active\\!*\n\n"
        f"Monitoring *{total} symbols* \\(all F\\&O stocks \\+ Nifty50, Sensex, BankNifty\\)\n\n"
        "🟢 EMA5 crosses *above* EMA20 → Bullish alert\n"
        "🔴 EMA5 crosses *below* EMA20 → Bearish alert\n\n"
        "*Commands:*\n"
        "/start \\— Subscribe to all alerts\n"
        "/stop \\— Unsubscribe\n"
        "/watchlist \\— Set your personal stock filter\n"
        "/mylist \\— View your current watchlist\n"
        "/clearlist \\— Reset \\(receive all stock alerts\\)\n"
        "/status \\<SYMBOL\\> \\— Check live EMA status\n"
        "/chart \\<SYMBOL\\> \\— On\\-demand chart\n"
        "/symbols \\— List all tracked F\\&O symbols\n\n"
        "⏰ Scans every 5 min during market hours \\(9:15–15:30 IST\\)",
        parse_mode=ParseMode.MARKDOWN_V2,
    )


async def cmd_stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subscribed_chats.discard(update.effective_chat.id)
    await update.message.reply_text("❌ Unsubscribed. Send /start to re-enable.")


async def cmd_symbols(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send list of all tracked symbols."""
    names  = sorted(FNO_STOCKS.keys())
    chunks = [names[i:i+30] for i in range(0, len(names), 30)]
    await update.message.reply_text(
        f"📋 *Tracking {len(names)} symbols:*",
        parse_mode=ParseMode.MARKDOWN,
    )
    for chunk in chunks:
        await update.message.reply_text("  •  " + "\n  •  ".join(chunk))


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Usage: /status RELIANCE  or  /status nifty50"""
    if not context.args:
        await update.message.reply_text(
            "Usage: `/status SYMBOL`\nExample: `/status RELIANCE`\n"
            "Use /symbols to see all available symbols.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    query = " ".join(context.args).upper().strip()
    # Fuzzy match
    name = None
    for k in FNO_STOCKS:
        if k.upper() == query or k.upper().startswith(query):
            name = k
            break

    if not name:
        await update.message.reply_text(
            f"⚠️ Symbol `{query}` not found. Use /symbols to see all tracked symbols.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    ticker = FNO_STOCKS[name]
    await update.message.reply_text(f"⏳ Fetching data for *{name}*…",
                                    parse_mode=ParseMode.MARKDOWN)
    df = fetch_ohlcv(ticker)
    if df is None:
        await update.message.reply_text(f"⚠️ No data available for {name}.")
        return

    df    = compute_emas(df)
    curr  = df["Signal"].iloc[-1]
    e5    = float(df[f"EMA{EMA_SHORT}"].iloc[-1])
    e20   = float(df[f"EMA{EMA_LONG}"].iloc[-1])
    price = float(df["Close"].iloc[-1])
    ts    = df.index[-1].astimezone(IST).strftime("%H:%M IST")
    emoji = "🟢" if curr == "bullish" else "🔴"

    await update.message.reply_text(
        f"{emoji} *{name}* — EMA Status\n\n"
        f"💰 Price : ₹`{price:,.2f}` @ `{ts}`\n"
        f"📐 EMA{EMA_SHORT}  : `{e5:,.2f}`\n"
        f"📐 EMA{EMA_LONG} : `{e20:,.2f}`\n"
        f"📊 Trend : {'Bullish ↑' if curr == 'bullish' else 'Bearish ↓'}",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_chart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Usage: /chart RELIANCE"""
    if not context.args:
        await update.message.reply_text(
            "Usage: `/chart SYMBOL`\nExamples: `/chart TCS`  `/chart nifty50`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    query = " ".join(context.args).upper().strip()
    name  = None
    for k in FNO_STOCKS:
        if k.upper() == query or k.upper().startswith(query):
            name = k
            break

    if not name:
        await update.message.reply_text(
            f"⚠️ Symbol `{query}` not found. Use /symbols to list all.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    await update.message.reply_text(f"📊 Generating chart for *{name}*…",
                                    parse_mode=ParseMode.MARKDOWN)
    df = fetch_ohlcv(FNO_STOCKS[name])
    if df is None:
        await update.message.reply_text(f"⚠️ No data for {name} right now.")
        return

    df     = compute_emas(df)
    signal = df["Signal"].iloc[-1]
    price  = float(df["Close"].iloc[-1])
    e5     = float(df[f"EMA{EMA_SHORT}"].iloc[-1])
    e20    = float(df[f"EMA{EMA_LONG}"].iloc[-1])
    ts     = df.index[-1].astimezone(IST).strftime("%d %b %Y %H:%M IST")

    chart = plot_chart(df, name, signal)
    cap   = (
        f"📊 *{name} — Live Chart*\n"
        f"💰 ₹`{price:,.2f}` | ⏰ `{ts}`\n"
        f"EMA{EMA_SHORT}: `{e5:,.2f}` | EMA{EMA_LONG}: `{e20:,.2f}`\n"
        f"Trend: {'🟢 Bullish' if signal == 'bullish' else '🔴 Bearish'}"
    )
    with open(chart, "rb") as img:
        await update.message.reply_photo(photo=img, caption=cap,
                                         parse_mode=ParseMode.MARKDOWN)
    try:
        os.unlink(chart)
    except Exception:
        pass


async def cmd_watchlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    /watchlist          → show interactive keyboard to pick stocks
    /watchlist ADD TCS  → add TCS to watchlist
    /watchlist REMOVE TCS
    """
    chat_id = update.effective_chat.id

    if context.args:
        action = context.args[0].upper()
        symbol = " ".join(context.args[1:]).upper().strip() if len(context.args) > 1 else ""

        # find matching name
        matched = next((k for k in FNO_STOCKS if k.upper() == symbol), None)
        if not matched:
            await update.message.reply_text(
                f"⚠️ Symbol `{symbol}` not found. Use /symbols to list all.",
                parse_mode=ParseMode.MARKDOWN,
            )
            return

        if action == "ADD":
            user_watchlist[chat_id].add(matched)
            await update.message.reply_text(
                f"✅ *{matched}* added to your watchlist.\n"
                f"Current: {len(user_watchlist[chat_id])} stocks\n\n"
                "Use /mylist to view your full watchlist.",
                parse_mode=ParseMode.MARKDOWN,
            )
        elif action == "REMOVE":
            user_watchlist[chat_id].discard(matched)
            await update.message.reply_text(
                f"🗑 *{matched}* removed from your watchlist.",
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await update.message.reply_text(
                "Usage:\n`/watchlist add RELIANCE`\n`/watchlist remove RELIANCE`",
                parse_mode=ParseMode.MARKDOWN,
            )
        return

    # No args — show instructions
    await update.message.reply_text(
        "📋 *Manage Your Watchlist*\n\n"
        "By default you receive alerts for ALL F\\&O stocks\\.\n"
        "Set a watchlist to only receive alerts for specific stocks:\n\n"
        "`/watchlist add RELIANCE` \\— add stock\n"
        "`/watchlist remove RELIANCE` \\— remove stock\n"
        "`/mylist` \\— view your watchlist\n"
        "`/clearlist` \\— reset \\(receive all stocks again\\)\n\n"
        "Example: Add top 5 stocks:\n"
        "`/watchlist add RELIANCE`\n"
        "`/watchlist add TCS`\n"
        "`/watchlist add HDFCBANK`\n"
        "`/watchlist add INFY`\n"
        "`/watchlist add ICICIBANK`",
        parse_mode=ParseMode.MARKDOWN_V2,
    )


async def cmd_mylist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    wl = user_watchlist.get(chat_id, set())
    if not wl:
        await update.message.reply_text(
            "📋 Your watchlist is *empty* — you receive alerts for ALL F&O stocks.\n"
            "Use `/watchlist add SYMBOL` to filter.",
            parse_mode=ParseMode.MARKDOWN,
        )
    else:
        names = sorted(wl)
        await update.message.reply_text(
            f"📋 *Your Watchlist* ({len(names)} stocks):\n\n" +
            "\n".join(f"  • {n}" for n in names) +
            "\n\nUse `/watchlist add` or `/watchlist remove` to manage.",
            parse_mode=ParseMode.MARKDOWN,
        )


async def cmd_clearlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_watchlist.pop(update.effective_chat.id, None)
    await update.message.reply_text(
        "✅ Watchlist cleared — you will now receive alerts for ALL F&O stocks."
    )


# ══════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════════════
#  HEALTH CHECK  (keeps Railway / Render free tier alive)
# ══════════════════════════════════════════════════════════════════════
async def health_ping(context: ContextTypes.DEFAULT_TYPE):
    """Logs a heartbeat every 30 min so cloud host sees activity."""
    now = datetime.now(IST).strftime("%d %b %Y %H:%M IST")
    log.info("💓 Heartbeat — %s | subscribed chats: %d | tracked: %d symbols",
             now, len(subscribed_chats), len(FNO_STOCKS))


# ══════════════════════════════════════════════════════════════════════
#  GRACEFUL SHUTDOWN
# ══════════════════════════════════════════════════════════════════════
def handle_sigterm(*_):
    log.info("🛑 SIGTERM received — shutting down gracefully…")
    sys.exit(0)


# ══════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════
def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("╔══════════════════════════════════════════════╗")
        print("║  ❌  TELEGRAM_BOT_TOKEN not set!             ║")
        print("║                                              ║")
        print("║  Set on Railway: Variables tab               ║")
        print("║  Key:   TELEGRAM_BOT_TOKEN                   ║")
        print("║  Value: your_bot_token_from_botfather        ║")
        print("╚══════════════════════════════════════════════╝")
        return

    # Handle cloud SIGTERM gracefully
    signal.signal(signal.SIGTERM, handle_sigterm)

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )

    # Commands
    app.add_handler(CommandHandler("start",     cmd_start))
    app.add_handler(CommandHandler("stop",      cmd_stop))
    app.add_handler(CommandHandler("symbols",   cmd_symbols))
    app.add_handler(CommandHandler("status",    cmd_status))
    app.add_handler(CommandHandler("chart",     cmd_chart))
    app.add_handler(CommandHandler("watchlist", cmd_watchlist))
    app.add_handler(CommandHandler("mylist",    cmd_mylist))
    app.add_handler(CommandHandler("clearlist", cmd_clearlist))

    # Jobs
    app.job_queue.run_repeating(scheduled_scan,
                                interval=CHECK_EVERY_SECONDS,
                                first=15)
    app.job_queue.run_repeating(health_ping,
                                interval=1800,   # every 30 min
                                first=60)

    log.info("🤖 NSE F&O EMA Bot started — tracking %d symbols", len(FNO_STOCKS))
    log.info("📡 Scan interval: every %d seconds (market hours only)", CHECK_EVERY_SECONDS)
    log.info("☁️  Running in cloud mode — 24/7")

    app.run_polling(
        drop_pending_updates=True,
        allowed_updates=["message", "callback_query"],
    )


if __name__ == "__main__":
    main()
