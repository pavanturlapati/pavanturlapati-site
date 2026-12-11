"""Manual smoke test, no upload or persistent state."""
from urllib.request import Request,urlopen
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
from render import render,read_game

def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'PT chess replay validation (https://pavanturlapati.com)'}),timeout=30) as response:
        return json.load(response)

def main():
    now=datetime.now(timezone.utc)
    months={now.strftime('%Y/%m'),(now.replace(day=1)-timedelta(days=1)).strftime('%Y/%m')}
    games={}
    for month in sorted(months):
        for g in fetch('https://api.chess.com/pub/player/ptspam/games/'+month)['games']:
            if g.get('rules')=='chess' and g.get('pgn') and g.get('end_time') and g.get('url'):
                games[g['url']]=g
    folder=Path('replay-preview');folder.mkdir(exist_ok=True)
    selected=sorted(games.values(),key=lambda g:g['end_time'],reverse=True)[:2]
    if not selected: raise RuntimeError('No completed games available for preview')
    for i,g in enumerate(selected):
        p=folder/f'game-{i}.pgn';p.write_text(g['pgn'],encoding='utf-8')
        print(render(read_game(p,'ptspam'),'ptspam','/usr/games/stockfish',12,folder/f'game-{i}.mp4'))

if __name__=='__main__': main()
