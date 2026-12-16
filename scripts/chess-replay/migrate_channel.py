"""One-time migration of the five documented chess uploads only."""
import json, os, sys, time, tempfile
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlencode

sys.path.insert(0, str(Path.cwd()/'scripts/chess-replay'))
from youtube import YouTube, request, API, MUSIC_CHANNEL_ID, marker, metadata
from orchestrate import STATE, MANIFEST, save, commit, result_for
from daily import BASE, fetch, game_id, eligible

EXPECTED='UCHiYISVbVstFg5Vhivn5Yew'
TARGETS={
    'live:189236508200':'mAe7xPa943w',
    'live:189285891758':'oSfz8HvmWps',
    'live:189578897456':'5552_EtdHlY',
    'live:189668720814':'N3KB4lSg3So',
    'live:189680700234':'Vw83bAX5OXI',
}

class MigrationYouTube(YouTube):
    def __init__(self):
        def silent_transport(url,method='GET',data=None,headers=None):
            if url.startswith('https://www.googleapis.com/upload/youtube/v3/videos?'):
                url+='&notifySubscribers=false'
            return request(url,method,data,headers)
        super().__init__(silent_transport)
        if self.channel!=EXPECTED: raise RuntimeError('Wrong chess channel')
    def find(self,key):
        if key not in TARGETS: raise ValueError('Not a migration target')
        try: return super().find(key)
        except RuntimeError as e:
            if str(e)=='Historical video not found; reconcile manually': return None
            raise

class OldChannel:
    def __init__(self):
        creds={k:os.environ['YOUTUBE_'+k.upper()] for k in ('client_id','client_secret','refresh_token')}
        _,body=request('https://oauth2.googleapis.com/token','POST',urlencode(dict(creds,grant_type='refresh_token')).encode(),{'Content-Type':'application/x-www-form-urlencoded'})
        self.auth={'Authorization':'Bearer '+json.loads(body)['access_token']}
        channels=self.api('channels',{'part':'id,contentDetails','mine':'true'}).get('items',[])
        if [c['id'] for c in channels]!=[MUSIC_CHANNEL_ID]: raise RuntimeError('Old authorization does not match music channel')
        self.playlist=channels[0]['contentDetails']['relatedPlaylists']['uploads']
    def api(self,resource,params,body=None):
        headers=dict(self.auth)
        if body is not None: headers['Content-Type']='application/json'
        return json.loads(request(API+resource+'?'+urlencode(params),'PUT' if body is not None else 'GET',json.dumps(body).encode() if body is not None else None,headers)[1])
    def video(self,vid):
        items=self.api('videos',{'part':'snippet,status','id':vid}).get('items',[])
        if len(items)!=1 or items[0]['id']!=vid or items[0]['snippet']['channelId']!=MUSIC_CHANNEL_ID:
            raise RuntimeError('Source video or channel mismatch')
        return items[0]
    def unlist(self,vid):
        if vid not in TARGETS.values(): raise ValueError('Not an approved old video')
        item=self.video(vid)
        status=item['status']
        if status['privacyStatus']=='unlisted': return
        if status['privacyStatus']!='public': raise RuntimeError('Unexpected old visibility')
        writable={k:status[k] for k in ('license','embeddable','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia') if k in status}
        writable['privacyStatus']='unlisted'
        self.api('videos',{'part':'status'},{'id':vid,'status':writable})
        if self.video(vid)['status']['privacyStatus']!='unlisted': raise RuntimeError('Unlisting not confirmed')

def verified(target,vid,key):
    for _ in range(18):
        items=target.api('videos',{'part':'snippet,status,processingDetails','id':vid}).get('items',[])
        if len(items)==1:
            item=items[0]
            if item['snippet']['channelId']!=EXPECTED:
                raise RuntimeError('Replacement channel mismatch')
            desc=item['snippet'].get('description','')
            if marker(key) not in desc.split():
                # Only repair the exact known malformed line break on the already
                # uploaded migration receipt. Preserve title and all writable metadata.
                bad='\\n'+marker(key)
                if vid!='Bzg9-6rJoh4' or key!='live:189236508200' or bad not in desc:
                    raise RuntimeError('Replacement game marker mismatch')
                snippet={k:item['snippet'][k] for k in ('title','description','tags','categoryId','defaultLanguage','defaultAudioLanguage') if k in item['snippet']}
                snippet['description']=desc.replace(bad,'\n'+marker(key))
                target.transport(API+'videos?part=snippet','PUT',json.dumps({'id':vid,'snippet':snippet}).encode(),dict(target.auth,**{'Content-Type':'application/json'}))
                print('Repaired existing upload game marker without reupload',vid,flush=True)
                continue
            status=item['status']
            if status.get('privacyStatus')=='public' and (status.get('uploadStatus')=='processed' or item.get('processingDetails',{}).get('processingStatus')=='succeeded'):
                return
            if status.get('uploadStatus') in ('failed','rejected','deleted'): raise RuntimeError('Replacement upload failed')
        time.sleep(10)
    raise RuntimeError('Replacement is not yet confirmed public and processed')

def persist(state,manifest,msg):
    save(STATE,state);commit([STATE],msg)

def load_state():
    state=json.loads(STATE.read_text());manifest=json.loads(MANIFEST.read_text())
    for key,old in TARGETS.items():
        rec=state['games'][key]
        if rec['destinations'].get('youtube')!='published' or rec.get('youtubeMigration',{}).get('oldVideoId',rec['videoId'])!=old:
            raise RuntimeError('Ledger mismatch for '+key)
    return state,manifest

def migrate():
    state,manifest=load_state()
    target=MigrationYouTube();old=OldChannel()
    sources={key:old.video(vid) for key,vid in TARGETS.items()}
    archives={}
    games={}
    for key,vid in TARGETS.items():
        rec=state['games'][key]
        month=datetime.fromtimestamp(rec['ended'],timezone.utc).strftime('%Y/%m')
        if month not in archives: archives[month]=fetch(BASE+'/games/'+month)['games']
        game=next((v for v in archives[month] if game_id(v)==key and eligible(v,int(time.time()))),None)
        if not game: raise RuntimeError('PGN unavailable for '+key)
        games[key]=game
    print('Verified five source videos and exact PGNs',flush=True)
    for key,vid in TARGETS.items():
        rec=state['games'][key];source=sources[key]
        m=rec.setdefault('youtubeMigration',{'oldVideoId':vid,'state':'pending'})
        if m.get('newVideoId'):
            new=m['newVideoId']
        else:
            found=target.find(key)
            if found:
                new=found['id']
            else:
                if m['state']=='uncertain': raise RuntimeError('Ambiguous prior upload; reconcile before retry: '+key)
                opponent,result=result_for(games[key])
                payload=metadata(key,opponent,result)
                snippet=source['snippet']
                for field in ('title','description','tags','categoryId','defaultLanguage','defaultAudioLanguage'):
                    if field in snippet: payload['snippet'][field]=snippet[field]
                if marker(key) not in payload['snippet']['description'].split():
                    payload['snippet']['description']+='\n'+marker(key)
                with tempfile.TemporaryDirectory() as folder:
                    p=Path(folder)/'game.pgn';p.write_text(games[key]['pgn'],encoding='utf-8')
                    video=Path(folder)/'game.mp4'
                    from render import render, read_game
                    render(read_game(p,'ptspam'),'ptspam','/usr/games/stockfish',12,video)
                    def intent(*_):
                        m['state']='uncertain';persist(state,manifest,'Record migration upload intent '+key)
                    item=target.upload(key,video,payload,intent)
                    new=item['videoId']
            m.update(newVideoId=new,state='accepted')
            persist(state,manifest,'Record chess migration receipt '+key)
        verified(target,new,key)
        m['state']='verified'
        rec['videoId']=new
        persist(state,manifest,'Verify replacement chess video '+key)
        print('Migrated',key,vid,'->',new,flush=True)

def cleanup():
    state,manifest=load_state()
    target=MigrationYouTube();old=OldChannel()
    # Verify all replacement videos and manifest before any old video is modified.
    for key,vid in TARGETS.items():
        rec=state['games'][key];m=rec.get('youtubeMigration',{})
        if m.get('state') not in ('verified','complete') or rec['videoId']!=m.get('newVideoId'):
            raise RuntimeError('Incomplete replacement '+key)
        verified(target,rec['videoId'],key)
        old.video(vid)
    for key,vid in TARGETS.items():
        old.unlist(vid)
        state['games'][key]['youtubeMigration']['state']='complete'
        persist(state,manifest,'Record unlisted original chess video '+key)
        print('Original unlisted',key,vid,flush=True)

if __name__=='__main__':
    if os.environ.get('CHESS_MIGRATION')!='true': raise SystemExit('Migration not authorized')
    if sys.argv[1:]==['upload']: migrate()
    elif sys.argv[1:]==['unlist']: cleanup()
    else: raise SystemExit('Explicit migration phase required')
