"""Daily orchestration. Default is read-only; apply requires durable Git state."""
import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path
from daily import discover, pending, retrieve, seed, game_id, eligible, BASE, fetch
from youtube import YouTube, metadata, KNOWN

ROOT=Path(__file__).resolve().parents[2]
STATE=ROOT/'data/chess-publishing-state.json'
MANIFEST=ROOT/'data/chess-replays.json'

def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    tmp.replace(path)

def commit(paths,message):
    subprocess.run(['git','add',*[str(p.relative_to(ROOT)) for p in paths]],cwd=ROOT,check=True)
    if subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode==0: return
    subprocess.run(['git','commit','-m',message],cwd=ROOT,check=True)
    # No force-push; if another job changed main, stop before uploading.
    subprocess.run(['git','push','origin','HEAD:main'],cwd=ROOT,check=True)

def initial(manifest):
    state=seed(max(r['ended'] for r in manifest)+1)
    for r in manifest:
        state['games'][r['gameId']]={'ended':r['ended'],'url':'https://www.chess.com/game/'+r['gameId'].replace(':','/'),
        'selection':'selected','destinations':{'youtube':'published'},'videoId':r['videoId']}
    return state

def result_for(g):
    mine='white' if g['white']['username'].casefold()=='ptspam' else 'black'
    other='black' if mine=='white' else 'white'
    result=g[mine]['result']
    draws={'agreed','repetition','stalemate','insufficient','50move','timevsinsufficient'}
    return g[other]['username'],'win' if result=='win' else 'draw' if result in draws else 'loss'

def update_manifest(manifest,row):
    by_id={r['gameId']:r for r in manifest}
    by_id[row['gameId']]=row
    return sorted(by_id.values(),key=lambda r:r['ended'],reverse=True)[:2]

def run(apply=False):
    now=int(time.time())
    manifest=json.loads(MANIFEST.read_text())
    state=json.loads(STATE.read_text()) if STATE.exists() else initial(manifest)
    games=retrieve(state,now)
    updated=discover(state,games,now)
    queue=pending(updated)
    print(json.dumps({'mode':'apply' if apply else 'dry-run','pending':queue}))
    if not apply: return
    # Persist selection before rendering or publishing. Avoid rewriting the watermark on empty days.
    if updated['games']!=state['games'] or not STATE.exists():
        save(STATE,updated);commit([STATE],'Record chess discovery')
    else:
        updated=state
    # Reconcile uncertain uploads without resubmitting. A known video can be recovered after a crash.
    uncertain=[k for k,v in updated['games'].items() if v['destinations'].get('youtube') in ('uncertain','accepted')]
    if not queue and not uncertain: return
    yt=YouTube()
    available={game_id(g):g for g in games if eligible(g,now)}
    def finalize(key,record,item):
        vid=item['videoId']
        record['videoId']=vid
        record['destinations']['youtube']='published' if item.get('privacy')=='public' else 'accepted'
        if item.get('privacy')=='public':
            nonlocal manifest
            manifest=update_manifest(manifest,{'gameId':key,'videoId':vid,'ended':record['ended'],'opponent':record['opponent'],'result':record['result']})
            save(MANIFEST,manifest)
        save(STATE,updated);commit([STATE,MANIFEST],'Record YouTube publication')
    for key in uncertain:
        item=yt.preflight(key)
        if item['status']=='already_uploaded': finalize(key,updated['games'][key],item)
    for key in queue:
        record=updated['games'][key]
        g=available.get(key)
        if not g:
            # Retry old pending games via the archive corresponding to completion.
            from datetime import datetime,timezone
            month=datetime.fromtimestamp(record['ended'],timezone.utc).strftime('%Y/%m')
            g=next((v for v in fetch(BASE+'/games/'+month)['games'] if game_id(v)==key),None)
        if not g: continue
        opponent,result=result_for(g)
        record.update(opponent=opponent,result=result)
        existing=yt.preflight(key)
        if existing['status']=='already_uploaded':
            finalize(key,record,existing);continue
        from render import render,read_game
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'game.pgn';p.write_text(g['pgn'],encoding='utf-8')
            video=Path(folder)/'game.mp4'
            render(read_game(p,'ptspam'),'ptspam','/usr/games/stockfish',12,video)
            def intent(_):
                record['destinations']['youtube']='uncertain'
                save(STATE,updated);commit([STATE],'Record upload intent')
            item=yt.upload(key,video,metadata(key,opponent,result),intent)
            finalize(key,record,item)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    if args.apply:
        import os
        if os.environ.get('GITHUB_REF')!='refs/heads/main' or os.environ.get('CHESS_PUBLISH')!='true':
            raise SystemExit('Publishing disabled')
    run(args.apply)
