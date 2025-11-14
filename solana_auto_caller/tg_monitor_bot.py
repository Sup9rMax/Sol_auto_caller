import aiohttp
import html
from datetime import datetime
from aiogram import Bot

bot = Bot(token=API_TOKEN)

def format_market_cap(value):
    try:
        value = float(value)
        if value >= 1_000_000_000:
            return f"${value / 1_000_000_000:.2f}B"
        elif value >= 1_000_000:
            return f"${value / 1_000_000:.2f}M"
        elif value >= 1_000:
            return f"${value / 1_000:.2f}K"
        else:
            return f"${value:.2f}"
    except:
        return "$0.00"

async def get_token_info(token):
    url = f'https://solana-gateway.moralis.io/token/mainnet/{token}/metadata'
    headers = {
        "Accept": "application/json",
        "X-API-Key": MORALIS_API_KEY
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                name = data.get('name', 'Unknown')
                ticker = data.get('symbol', 'N/A')
                fdv_raw = data.get('fullyDilutedValue')
                fdv = float(fdv_raw) if fdv_raw is not None else None
                return name, ticker, fdv
    return None, None, None

async def send_token_address(bot, token, channel_id_lowcap=CHANNEL_ID_LOWCAP, channel_id_main=CHANNEL_ID):
    try:
        name, ticker, fdv = await get_token_info(token)

        if fdv is None or fdv <= 0:
            print(f"⚠️ Пропущен токен {token}, так как FDV отсутствует или <= 0")
            return

        name = html.escape(name or "Unknown")
        ticker = html.escape(ticker or "N/A")

        message = (
            f"🚀 <b>{ticker} | {name}</b>\n"
            f"💰 <b>FDV:</b> {format_market_cap(fdv)}\n"
            f"📋 <b>CA:</b> <code>{token}</code>"
        )

        if fdv < 50000:
            await bot.send_message(channel_id_lowcap, message, parse_mode="HTML", disable_web_page_preview=True)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Отправлено: {ticker} в канал LOWCAP")
        elif fdv < 200000:
            await bot.send_message(channel_id_main, message, parse_mode="HTML", disable_web_page_preview=True)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Отправлено: {ticker} в канал MAIN")
        else:
            print(f"⚠️ Пропущен токен {token}, так как FDV > 200k")

    except Exception as e:
        print(f"Ошибка отправки в Telegram: {e}")
