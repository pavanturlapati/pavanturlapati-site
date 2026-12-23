"""Daily orchestration. Default is read-only; apply requires durable Git state."""
import argparse
import json
import subprocess
import tempfile
import time
import os
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from meta import Meta, MetaError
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
    # POCs are historical, never backfill untested destinations.
    for key,record in state['games'].items():
        record['destinations'].update(facebook='disabled',instagram='disabled',threads='disabled')
        # Retain historical POC receipt only; TikTok is never an active destination.
        if key=='live:189236508200':
            record['destinations'].update(facebook='published',instagram='published',threads='published',tiktok='published')
            record['platformIds']={'facebook':'3162488277419925','instagram':'17998805774846309','threads':'18126001667318735','tiktok':'7718064999960268062'}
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

class PersistenceError(RuntimeError):
    """Stop admitting new uploads when the durable journal cannot be written."""


def publish_destinations(key,record,video,caption,opponent,result,persist,finalize):
    # One immutable MP4 per game. Only ledger mutations and git operations
    # are serialized; the network calls (including media processing waits) overlap.
    platforms=[p for p in ('youtube','facebook','instagram','threads')
               if record['destinations'].get(p) in ('pending','retryable')]
    if not platforms: return []
    journal_lock=Lock()
    journal_failed=False

    def write(action):
        nonlocal journal_failed
        with journal_lock:
            if journal_failed:
                raise PersistenceError('Publication journal unavailable')
            try:
                action()
            except Exception as exc:
                journal_failed=True
                raise PersistenceError('Publication journal write failed') from exc

    def worker(platform):
        cid=None
        def intent(*_):
            def change():
                record['destinations'][platform]='uncertain'
                persist('Record '+platform+' upload intent')
            write(change)
        def container(value):
            nonlocal cid
            cid=value
            def change():
                record.setdefault('containers',{})[platform]=value
                persist('Record '+platform+' media container')
            write(change)
        def published(pid):
            def change():
                record.setdefault('platformIds',{})[platform]=pid
                record['destinations'][platform]='published'
                persist('Record '+platform+' publication')
            write(change)
        try:
            if platform=='youtube':
                item=YouTube().upload(key,video,metadata(key,opponent,result,title=record.get('storyHook',{}).get('title')),intent)
                write(lambda: finalize(key,record,item))
                return
            m=Meta(platform)
            if platform=='facebook':
                response=m.publish_facebook(video,caption,intent,container)
                if not response.get('success'): raise RuntimeError('Not confirmed')
                published(cid)
            elif platform=='instagram':
                published(m.publish_instagram(video,caption,intent,container)['id'])
            else:
                with stage(video,key) as url:
                    published(m.publish_hosted(url,caption,intent,container)['id'])
        except PersistenceError:
            # Other already-admitted requests may still finish, but their durable
            # uncertain intent prevents an automatic duplicate on a later run.
            raise
        except Exception as exc:
            with journal_lock:
                status=record['destinations'].get(platform)
            reason = str(exc) if isinstance(exc, MetaError) else type(exc).__name__
            if platform in META and status == 'uncertain':
                print(f'::warning::{key} {platform} unconfirmed ({reason}), queued for recovery')
                return
            print(platform,'failed:',key,reason,'state:',status)
            return (key,platform)

    failures=[]
    fatal=None
    with ThreadPoolExecutor(max_workers=len(platforms),thread_name_prefix='chess-publish') as pool:
        futures=[pool.submit(worker,p) for p in platforms]
        for future in as_completed(futures):
            try:
                failure=future.result()
                if failure: failures.append(failure)
            except PersistenceError as exc:
                fatal=exc
    # Join all workers before removing the video or starting another game.
    if fatal: raise fatal
    return failures


META = ('facebook', 'instagram', 'threads')
MAX_CHECKS = 3


def recovery_queue(state):
    return [(key, platform) for key, record in state['games'].items()
            for platform in META
            if record['destinations'].get(platform) == 'uncertain'
            and record.get('recoveryChecks', {}).get(platform, 0) < MAX_CHECKS]


def reconcile_meta(state, tasks, persist):
    failures = []
    for key, platform in tasks:
        record = state['games'][key]
        checks = record.setdefault('recoveryChecks', {})
        cid = record.get('containers', {}).get(platform)
        try:
            status, pid = Meta(platform).recover(key, cid)
        except Exception as exc:
            status = str(exc) if isinstance(exc, MetaError) else type(exc).__name__
        if status == 'PUBLISHED':
            if pid:
                record.setdefault('platformIds', {})[platform] = pid
            record['destinations'][platform] = 'published'
            checks.pop(platform, None)
            persist('Confirm ' + platform + ' publication')
            continue
        checks[platform] = checks.get(platform, 0) + 1
        count = checks[platform]
        persist('Record ' + platform + ' recovery check')
        if count >= MAX_CHECKS:
            failures.append((key, platform + ' requires manual review'))
        level = 'error' if count >= MAX_CHECKS else 'warning'
        print(f'::{level}::{key} {platform} check {count}/{MAX_CHECKS}: {status}')
    return failures


def run(apply=False):
    now=int(time.time())
    state=json.loads(STATE.read_text()) if STATE.exists() else initial(json.loads(MANIFEST.read_text()))
    games=retrieve(state,now)
    updated=discover(state,games,now)
    queue=pending(updated)
    recovery = recovery_queue(updated)
    # The workflow gates --apply on the dry run's pending list.
    work = list(dict.fromkeys(queue + [key for key, _ in recovery]))
    print(json.dumps({'mode':'apply' if apply else 'dry-run','pending':work}))
    if not apply: return
    # Persist selection before rendering or publishing. Avoid rewriting the watermark on empty days.
    if updated['games']!=state['games'] or not STATE.exists():
        save(STATE,updated);commit([STATE],'Record chess discovery')
    else:
        updated=state
    # Independent destinations; never retry an ambiguous transfer automatically.
    uncertain=[k for k,v in updated['games'].items() if v['destinations'].get('youtube') in ('uncertain','accepted')]
    if not queue and not uncertain and not recovery: return
    failures=[]
    available={game_id(g):g for g in games if eligible(g,now)}
    def persist(message):
        save(STATE,updated);commit([STATE],message)
    def finalize(key,record,item):
        vid=item['videoId']
        record['videoId']=vid
        record['destinations']['youtube']='published' if item.get('privacy')=='public' else 'accepted'
        persist('Record YouTube publication')
    failures.extend(reconcile_meta(updated, recovery, persist))
    for key in uncertain:
        try:
            item=YouTube().preflight(key)
            if item['status']=='already_uploaded': finalize(key,updated['games'][key],item)
        except Exception as e:
            if isinstance(e,subprocess.CalledProcessError): raise
            print('YouTube reconciliation required:',key,type(e).__name__)
            failures.append((key,'youtube reconciliation'))
    for key in queue:
        record=updated['games'][key]
        g=available.get(key)
        if not g:
            from datetime import datetime,timezone
            month=datetime.fromtimestamp(record['ended'],timezone.utc).strftime('%Y/%m')
            g=next((v for v in fetch(BASE+'/games/'+month)['games'] if game_id(v)==key),None)
        if not g:
            failures.append((key,'game retrieval'));continue
        opponent,result=result_for(g)
        record.update(opponent=opponent,result=result)
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'game.pgn';p.write_text(g['pgn'],encoding='utf-8')
            video=Path(folder)/'game.mp4'
            try:
                from render import render,read_game
                rendered=render(read_game(p,'ptspam'),'ptspam','/usr/games/stockfish',12,video)
                record['storyHook']=rendered['hook']
            except Exception as e:
                print('Render failed:',key,type(e).__name__);failures.append((key,'render'));continue
            caption=record['storyHook']['title']+' | Game ID: '+key.split(':')[1]+' | Full analysis: https://pavanturlapati.com/hobbies/chess/ #Chess #ChessReplay'
            failures.extend(publish_destinations(key,record,video,caption,opponent,result,persist,finalize))
    if failures:
        raise SystemExit('Chess publishing needs attention: '+json.dumps(failures))

@contextmanager
def stage(video,key):
    repo=os.environ['GITHUB_REPOSITORY']
    tag='chess-stage-'+os.environ['GITHUB_RUN_ID']+'-'+key.replace(':','-')
    subprocess.run(['gh','release','create',tag,str(video),'--repo',repo,'--target',os.environ['GITHUB_SHA'],'--title','Temporary chess replay','--notes','Temporary media for Threads','--prerelease','--latest=false'],check=True,stdout=subprocess.DEVNULL)
    try:
        yield 'https://github.com/'+repo+'/releases/download/'+tag+'/'+video.name
    finally:
        subprocess.run(['gh','release','delete',tag,'--repo',repo,'--yes','--cleanup-tag'],check=True,stdout=subprocess.DEVNULL)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    if args.apply:
        import os
        if os.environ.get('GITHUB_REF')!='refs/heads/main' or os.environ.get('CHESS_PUBLISH')!='true':
            raise SystemExit('Publishing disabled')
    run(args.apply)
