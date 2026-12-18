"""Find chat ID without writing/printing the bot token. Run in a private terminal."""
import os
import requests


def main():
    token=os.environ.get('TELEGRAM_BOT_TOKEN')
    if not token:
        raise RuntimeError('Set TELEGRAM_BOT_TOKEN in your environment first')
    try:
        response=requests.get(f'https://api.telegram.org/bot{token}/getUpdates',timeout=25)
        data=response.json()
        if response.status_code != 200 or not data.get('ok'):
            raise ValueError()
    except Exception:
        raise RuntimeError('Could not read Telegram updates; check token and connectivity') from None
    chats={u['message']['chat']['id'] for u in data['result'] if 'message' in u and u['message']['chat']['type']=='private'}
    if not chats:
        print('Open your bot in Telegram, press Start and send hello, then run again.')
    for chat in chats:
        print(f'Private chat ID: {chat}')


if __name__=='__main__':
    try: main()
    except RuntimeError as e: print(str(e)); raise SystemExit(1)
