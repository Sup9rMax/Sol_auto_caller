import asyncio
import pandas as pd
import pandahouse
from datetime import datetime, timedelta
import pytz
import os

from tg_monitor_bot import bot, send_token_address

# Конфиги и пути
vilnius_tz = pytz.timezone('Europe/Vilnius')
pacific_tz = pytz.timezone('America/Los_Angeles')

connection = {
    'host': 'https://chess-beta.api.web3engineering.co.uk:28123',
    'database': 'default',
    'user': 'readonly_maxim_y',
    'password': 'eetfjkibуаеuy5771'
}

WALLETS_PATH = r'C:\Users\User\Downloads\орлы - Sheet1 (1).csv'
SAVE_PATH = r'C:\Users\User\Downloads\usdcc.csv'
SENT_TOKENS_FILE = r'C:\Users\User\Desktop\New Text Document.txt'

wallets_df = pd.read_csv(WALLETS_PATH, header=None, names=['wallet'])
target_wallets = wallets_df['wallet'].tolist()

token_seen_counter = {}

def load_sent_tokens():
    if os.path.isfile(SENT_TOKENS_FILE):
        with open(SENT_TOKENS_FILE, 'r') as f:
            return set(line.strip() for line in f if line.strip())
    return set()

def save_sent_token(token):
    with open(SENT_TOKENS_FILE, 'a') as f:
        f.write(f"{token}\n")

sent_tokens = load_sent_tokens()

async def monitor_database():
    last_seen_time = datetime.now(vilnius_tz).astimezone(pacific_tz) - timedelta(seconds=10)

    while True:
        try:
            since_str = last_seen_time.strftime('%Y-%m-%d %H:%M:%S')
            query = f"""
                WITH all_swaps AS (
                    SELECT fee_payer AS wallet, base_token AS token, block_time
                    FROM default.raydium_launchpad_swaps
                    WHERE direction = 'B'
                      AND base_token != 'So11111111111111111111111111111111111111112'
                      AND block_time > '{since_str}'

                    UNION ALL

                    SELECT signing_wallet AS wallet, base_token AS token, block_time
                    FROM default.pumpswap_all_swaps
                    WHERE direction = 'B'
                      AND base_token != 'So11111111111111111111111111111111111111112'
                      AND block_time > '{since_str}'

                    UNION ALL

                    SELECT signing_wallet AS wallet, base_coin AS token, block_time
                    FROM default.pumpfun_all_swaps
                    WHERE direction = 'buy'
                      AND base_coin != 'So11111111111111111111111111111111111111112'
                      AND block_time > '{since_str}'

                    UNION ALL

                    SELECT signing_wallet AS wallet, quote_coin AS token, block_time
                    FROM default.raydium_all_swaps
                    WHERE direction = 'S'
                      AND quote_coin != 'So11111111111111111111111111111111111111112'
                      AND block_time > '{since_str}'

                    UNION ALL

                    SELECT signing_wallet AS wallet, quote_coin AS token, block_time
                    FROM default.meteora_swaps
                    WHERE swap_for_y = 0
                      AND quote_coin != 'So11111111111111111111111111111111111111112'
                      AND block_time > '{since_str}'
                )

                SELECT * FROM all_swaps
                ORDER BY block_time ASC
            """

            df = pandahouse.read_clickhouse(query, connection=connection)
            df_unique = df.drop_duplicates(subset=['wallet', 'token', 'block_time'])
            df_target = df_unique[df_unique['wallet'].isin(target_wallets)]

            for _, row in df_target.iterrows():
                wallet, token = row['wallet'], row['token']

                if token not in token_seen_counter:
                    token_seen_counter[token] = set()

                token_seen_counter[token].add(wallet)

                if len(token_seen_counter[token]) >= 4 and token not in sent_tokens:
                    print(f"\n🔥 Новый токен у {len(token_seen_counter[token])} кошельков: {token}")

                    wallets = list(token_seen_counter[token])
                    df_to_save = pd.DataFrame({
                        'wallet': wallets,
                        'token': [token] * len(wallets)
                    })

                    if os.path.isfile(SAVE_PATH):
                        df_to_save.to_csv(SAVE_PATH, mode='a', header=False, index=False)
                    else:
                        df_to_save.to_csv(SAVE_PATH, mode='w', header=True, index=False)

                    await send_token_address(bot, token)

                    save_sent_token(token)
                    sent_tokens.add(token)

            if not df_unique.empty:
                last_seen_time = df_unique['block_time'].max() - timedelta(seconds=1)

        except Exception as e:
            print(f"⚠️ Ошибка запроса: {e}")

        print('ping')
        await asyncio.sleep(9)

async def main():
    await monitor_database()

if __name__ == '__main__':
    asyncio.run(main())
