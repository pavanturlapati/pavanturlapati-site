"""Chess-only YouTube preflight and resumable publishing adapter."""
import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError

API='https://www.googleapis.com/youtube/v3/'
MUSIC_CHANNEL_ID='UCFU8YEWra4gVVKbsffQLWqw'
CHESS_HANDLE='@ptchess56'
KNOWN={'live:189285891758':'oSfz8HvmWps','live:189236508200':'mAe7xPa943w'}

def request(url, method='GET', data=None, headers=None):
    try:
        with urlopen(Request(url,data=data,headers=headers or {},method=method),timeout=120) as response:
            return response.headers,response.read()
    except HTTPError as error:
        raise RuntimeError(f'HTTP {error.code}; check permissions/quota; reconcile before retry') from None

def marker(key):
    if not re.fullmatch(r'(live|daily):[0-9]+',key):
        raise ValueError('Invalid game ID')
    return 'https://www.chess.com/game/'+key.replace(':','/')

def metadata(key,opponent,result,title=None):
    link=marker(key)
    if result not in ('win','loss','draw'): raise ValueError('Invalid result')
    return {'snippet':{'title':title or {'win':'😎 I WON!','loss':'😩 I LOST!','draw':'🤝 I DREW!'}[result],
                       'description':f'Full chess game replay with Stockfish highlights.\n{link}\nhttps://pavanturlapati.com/hobbies/chess/',
                       'categoryId':'20','tags':['Chess','Chess replay']},
            'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False}}

class YouTube:
    def __init__(self, transport=request):
        self.transport=transport
        credentials={k:os.environ.get('CHESS_YOUTUBE_'+k.upper(),'') for k in ('client_id','client_secret')}
        credentials['refresh_token']=os.environ.get('CHESS_YOUTUBE_REFRESH_TOKEN','')
        if not all(credentials.values()): raise RuntimeError('Chess YouTube authorization not configured')
        _,body=transport('https://oauth2.googleapis.com/token','POST',
            urlencode(dict(credentials,grant_type='refresh_token')).encode(),
            {'Content-Type':'application/x-www-form-urlencoded'})
        self.auth={'Authorization':'Bearer '+json.loads(body)['access_token']}
        items=self.api('channels',{'part':'id,contentDetails','mine':'true'}).get('items',[])
        expected=self.api('channels',{'part':'id','forHandle':CHESS_HANDLE}).get('items',[])
        ids=[c['id'] for c in items]
        target=[c['id'] for c in expected]
        if len(ids)!=1 or ids!=target or MUSIC_CHANNEL_ID in ids:
            raise RuntimeError('Unexpected YouTube channel; chess uploads are blocked')
        self.channel=ids[0]
        self.playlist=items[0]['contentDetails']['relatedPlaylists']['uploads']

    def api(self, resource, params):
        return json.loads(self.transport(API+resource+'?'+urlencode(params),headers=self.auth)[1])

    def find(self,key):
        link=marker(key)
        old='https://chess56.pavanturlapati.com/analyze/'+key.replace(':','/')
        token=None
        seen=set()
        while True:
            params={'part':'snippet','playlistId':self.playlist,'maxResults':50}
            if token: params['pageToken']=token
            page=self.api('playlistItems',params)
            ids=[v['snippet']['resourceId']['videoId'] for v in page.get('items',[]) if v['snippet']['resourceId']['kind']=='youtube#video']
            if ids:
                for item in self.api('videos',{'part':'snippet,status','id':','.join(ids)}).get('items',[]):
                    description=item['snippet'].get('description','')
                    if item['id']==KNOWN.get(key) or link in description.split() or old in description.split():
                        return item
            token=page.get('nextPageToken')
            if not token: break
            if token in seen: raise RuntimeError('Repeated playlist page token')
            seen.add(token)
        # Known historical IDs must never be automatically uploaded again.
        if key in KNOWN: raise RuntimeError('Historical video not found; reconcile manually')
        return None

    def preflight(self,key):
        item=self.find(key)
        if item:
            return {'status':'already_uploaded','videoId':item['id'],'privacy':item.get('status',{}).get('privacyStatus')}
        return {'status':'ready','channel':self.channel}

    def upload(self,key,video,payload,record_intent):
        # The caller must durably persist intent before this method may transfer bytes.
        # A failure after intent is uncertain; do not retry blindly.
        existing=self.find(key)
        if existing: return {'status':'already_uploaded','videoId':existing['id'],'privacy':existing.get('status',{}).get('privacyStatus')}
        video=Path(video)
        size=video.stat().st_size
        if not size or size>100*1024*1024: raise ValueError('Invalid video size')
        record_intent(key)
        h,_=self.transport('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status','POST',
            json.dumps(payload).encode(),dict(self.auth,**{'Content-Type':'application/json','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(size)}))
        session=h.get('Location','')
        parsed=urlparse(session)
        if parsed.scheme!='https' or parsed.netloc!='www.googleapis.com': raise RuntimeError('Unexpected upload URL; reconcile')
        _,body=self.transport(session,'PUT',video.read_bytes(),dict(self.auth,**{'Content-Type':'video/mp4','Content-Length':str(size)}))
        item=json.loads(body)
        return {'status':'upload_accepted','videoId':item['id'],'privacy':item.get('status',{}).get('privacyStatus')}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--game',required=True)
    p.add_argument('--opponent',default='Opponent')
    p.add_argument('--result',choices=['win','loss','draw'],default='draw')
    p.add_argument('--authenticated',action='store_true')
    a=p.parse_args()
    payload=metadata(a.game,a.opponent,a.result)
    output=YouTube().preflight(a.game) if a.authenticated else {'status':'offline_dry_run','payload':payload}
    print(json.dumps(output))
    # CLI has no upload switch; production integration must supply a durable intent callback.

if __name__=='__main__': main()
