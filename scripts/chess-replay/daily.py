"""Dry-run daily selection. No uploads or remote writes."""
import argparse
import copy
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

USER = 'ptspam'
BASE = 'https://api.chess.com/pub/player/' + USER
DESTINATIONS = ('youtube', 'instagram', 'facebook', 'threads', 'tiktok')

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':'PT chess replay (https://pavanturlapati.com)'}), timeout=30) as response:
        return json.load(response)

def game_id(game):
    match = re.fullmatch(r'https://(?:www\.)?chess\.com/game/(live|daily)/(\d+)/?', game.get('url',''))
    return ':'.join(match.groups()) if match else None

def eligible(game, now):
    return (game_id(game) and game.get('rules') == 'chess' and game.get('pgn')
            and isinstance(game.get('end_time'), int) and 0 < game['end_time'] <= now
            and any(game.get(side,{}).get('username','').casefold()==USER for side in ('white','black')))

def seed(now):
    # Explicit initial cutover: historical games must not be posted automatically.
    return {'version': 1, 'watermark': now, 'games': {}}

def discover(state, games, now):
    if state['version'] != 1 or now < state['watermark']:
        raise ValueError('Invalid state or discovery time')
    result=copy.deepcopy(state)
    records=result['games']
    unique={game_id(g):g for g in games if eligible(g,now)}
    # Inclusive lower boundary permits games with identical completion timestamps.
    new=sorted((g for key,g in unique.items() if key not in records and g['end_time']>=state['watermark']),
               key=lambda g:(g['end_time'],game_id(g)), reverse=True)
    for i,g in enumerate(new):
        key=game_id(g)
        records[key]={'ended':g['end_time'],'url':g['url'],
                      'selection':'selected' if i<2 else 'skipped',
                      'destinations':{d:'disabled' if d!='youtube' else 'pending' for d in DESTINATIONS} if i<2 else {}}
    result['watermark']=now
    return result

def pending(state):
    return sorted((key for key,v in state['games'].items() if v['selection']=='selected'
                   and any(s in ('pending','retryable') for s in v['destinations'].values())),
                  key=lambda key:(state['games'][key]['ended'],key))[:2]

def retrieve(state, now):
    # Fetch all archive months spanning the watermark, plus one previous month.
    start=datetime.fromtimestamp(state['watermark'],timezone.utc).replace(day=1)
    start=(start-timedelta(days=1)).replace(day=1)
    end=datetime.fromtimestamp(now,timezone.utc)
    archives=fetch(BASE+'/games/archives')['archives']
    lo=start.strftime('%Y/%m'); hi=end.strftime('%Y/%m')
    games=[]
    for url in sorted(archives):
        if lo<=url[-7:]<=hi:
            games.extend(fetch(url)['games'])
    return games

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--state',type=Path)
    parser.add_argument('--seed-now',action='store_true')
    args=parser.parse_args()
    now=int(datetime.now(timezone.utc).timestamp())
    if args.seed_now and args.state: parser.error('Choose state or seed-now')
    if not args.seed_now and not args.state: parser.error('Explicit seed or existing state required')
    state=seed(now) if args.seed_now else json.loads(args.state.read_text())
    updated=discover(state,retrieve(state,now),now)
    print(json.dumps({'mode':'dry-run','pending':pending(updated),'proposed_state':updated},indent=2))
    # Never persist or publish in validation mode.

if __name__=='__main__': main()
