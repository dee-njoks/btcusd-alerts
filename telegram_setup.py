"""Find chat ID without writing/printing the bot token. Run in a private terminal."""
import os
import argparse
import requests


def main(deliver=False):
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
        raise SystemExit(1)
    if deliver:
        if len(chats) != 1:
            raise RuntimeError('Multiple private chats found; refusing ambiguous recipient')
        chat=next(iter(chats))
        try:
            response=requests.post(f'https://api.telegram.org/bot{token}/sendMessage',
                                   json={'chat_id':chat,'text':f'Setup only — your Telegram chat ID is: {chat}\nAdd this as TELEGRAM_CHAT_ID in your GitHub repository Secrets. No trade signal.'},timeout=25)
            if response.status_code != 200 or not response.json().get('ok'):
                raise ValueError()
        except Exception:
            raise RuntimeError('Telegram setup message failed; check your phone before retrying') from None
        print('Setup message accepted by Telegram. Chat ID and token were not logged.')
        return
    for chat in chats:
        print(f'Private chat ID: {chat}')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--send-chat-id',action='store_true')
    args=parser.parse_args()
    try: main(deliver=args.send_chat_id)
    except RuntimeError as e: print(str(e)); raise SystemExit(1)
