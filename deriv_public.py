"""Credential-free Deriv PUBLIC market data. No account or trading methods."""
import json
import ssl
import pandas as pd
from websockets.sync.client import connect
from market import frame

URL='wss://api.derivws.com/trading/v1/options/ws/public'


class PublicClient:
    def __init__(self,ws):
        self.ws=ws; self.sequence=0

    def request(self,payload):
        allowed={'active_symbols','ticks_history','ticks'}
        if len(set(payload)&allowed)!=1 or set(payload)-allowed-{'granularity','style','count','end'}:
            raise ValueError('Only allowlisted public market-data requests are permitted')
        self.sequence+=1
        self.ws.send(json.dumps({**payload,'req_id':self.sequence}))
        for _ in range(5):
            result=json.loads(self.ws.recv(timeout=20))
            if result.get('req_id')!=self.sequence: continue
            if 'error' in result:
                raise RuntimeError('Deriv public request rejected: '+str(result['error'].get('code','unknown')))
            return result
        raise RuntimeError('No matching Deriv public response')


def fetch(symbol='cryBTCUSD'):
    if symbol!='cryBTCUSD': raise ValueError('Only the verified public BTC/USD symbol is supported')
    with connect(URL,ssl=ssl.create_default_context(),open_timeout=15,close_timeout=3) as ws:
        client=PublicClient(ws)
        symbols=client.request({'active_symbols':'brief'})['active_symbols']
        info=next((r for r in symbols if r.get('underlying_symbol')==symbol),None)
        if not info or info.get('underlying_symbol_name')!='BTC/USD' or not info.get('exchange_is_open') or info.get('is_trading_suspended'):
            raise RuntimeError('Public BTC/USD is unavailable, closed or suspended')
        for _ in range(2):
            before=client.request({'ticks':symbol})['tick']
            data=client.request({'ticks_history':symbol,'style':'candles','granularity':300,'count':1500,'end':'latest'})
            tick=client.request({'ticks':symbol})['tick']
            if before.get('symbol')!=symbol or tick.get('symbol')!=symbol: raise ValueError('Tick symbol mismatch')
            for key in ('ask','bid','quote','epoch','pip_size'):
                if key not in tick: raise ValueError('Incomplete public tick')
            if int(before['epoch'])//300!=int(tick['epoch'])//300:
                continue  # old forming candle may have closed while history was in flight
            bars=frame([[int(r['epoch']),r['open'],r['high'],r['low'],r['close'],0] for r in data['candles']])
            return bars,tick
        raise RuntimeError('Candle boundary crossed during public history requests')
