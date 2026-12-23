"""Meta publishing primitives. CLI is read-only; production calls require durable intent."""
import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlencode,urlparse
from urllib.request import Request,urlopen
from urllib.error import HTTPError, URLError

GRAPH='https://graph.facebook.com/v27.0/'
THREADS='https://graph.threads.net/v1.0/'

class MetaError(RuntimeError):
    def __init__(self, status, error):
        code = error.get('code')
        sub = error.get('error_subcode')
        self.transient = (status in (408, 429) or status >= 500
                          or error.get('is_transient') is True)
        # Allow only numeric API diagnostics into the Actions log.
        super().__init__('Meta HTTP %d code=%s subcode=%s' % (
            status, code if isinstance(code, int) else '?',
            sub if isinstance(sub, int) else '?'))


def request(url,method='GET',data=None,headers=None):
    try:
        with urlopen(Request(url,data=data,headers=headers or {},method=method),timeout=120) as r:
            return json.loads(r.read())
    except HTTPError as e:
        # Never print tokens, raw response, or upload URLs.
        try:
            error = json.loads(e.read(65536)).get('error', {})
        except (ValueError, AttributeError, OSError):
            error = {}
        raise MetaError(e.code, error if isinstance(error, dict) else {}) from None

def numeric(value):
    if not re.fullmatch(r'[0-9]+',str(value)): raise ValueError('Invalid object ID')
    return str(value)

def hosted(url):
    p=urlparse(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.hostname in ('localhost','127.0.0.1','youtube.com','www.youtube.com','youtu.be'):
        raise ValueError('A fetchable HTTPS MP4 staging URL is required')
    return url

class Meta:
    def __init__(self,platform,transport=request):
        self.platform=platform;self.transport=transport
        if platform not in ('facebook','instagram','threads'): raise ValueError('Unknown platform')
        self.token=os.environ[platform.upper()+'_ACCESS_TOKEN']
        self.id=numeric(os.environ[platform.upper()+'_ACCOUNT_ID'])
        self.base=THREADS if platform=='threads' else GRAPH

    def api(self,path,params=None,post=False):
        headers={'Authorization':'Bearer '+self.token}
        form=urlencode(params or {})
        if post:
            headers['Content-Type']='application/x-www-form-urlencoded'
            return self.transport(self.base+path,'POST',form.encode(),headers)
        url = self.base + path + ('?' + form if form else '')
        # Only reads are safe to repeat after a lost response.
        for attempt in range(4):
            try:
                return self.transport(url, headers=headers)
            except (MetaError, URLError, OSError) as exc:
                if attempt == 3 or (isinstance(exc, MetaError) and not exc.transient):
                    raise
                time.sleep(2 ** (attempt + 1))

    def preflight(self):
        fields='id,name' if self.platform=='facebook' else 'id,username'
        item=self.api('me' if self.platform in ('facebook','threads') else self.id,{'fields':fields})
        if str(item.get('id'))!=self.id: raise RuntimeError('Account mismatch')
        expected='Pavan T Music' if self.platform=='facebook' else 'dpt4u56'
        actual=item.get('name' if self.platform=='facebook' else 'username','')
        if actual.casefold()!=expected.casefold(): raise RuntimeError('Unexpected account name')
        return {'platform':self.platform,'account':actual,'status':'connected'}

    def wait_container(self,container,sleep=time.sleep):
        field='status' if self.platform=='threads' else 'status_code'
        for _ in range(50):
            state=self.api(numeric(container),{'fields':field}).get(field)
            if state=='FINISHED': return
            if state in ('ERROR','EXPIRED','PUBLISHED'): raise RuntimeError('Container requires reconciliation: '+state)
            sleep(6)
        raise RuntimeError('Container not ready; reconcile before retry')

    def recover(self, key, container):
        """Return (state, media ID). Never create a replacement upload here."""
        self.preflight()
        if self.platform == 'facebook':
            if not container:
                return 'NO_CONTAINER', None
            status = self.api(numeric(container), {'fields': 'status'})['status']
            phase = status.get('publishing_phase', {})
            if phase.get('status') == 'complete' and phase.get('publish_status') == 'published':
                return 'PUBLISHED', container
            return 'UNCONFIRMED', None

        ig = self.platform == 'instagram'
        field = 'status_code' if ig else 'status'
        state = 'NO_CONTAINER'
        if container:
            try:
                state = self.api(numeric(container), {'fields': field}).get(field)
            except MetaError as exc:
                # Old containers may no longer be accessible. Check history only.
                if exc.transient:
                    raise
                state = 'UNAVAILABLE'
        if state == 'PUBLISHED':
            return state, None
        if state == 'IN_PROGRESS':
            return state, None
        # A history match proves publication. Absence alone never authorizes a reupload.
        text = 'caption' if ig else 'text'
        history = self.api(self.id + ('/media' if ig else '/threads'),
                           {'fields': 'id,' + text, 'limit': 50})
        marker = ' | Game ID: ' + key.split(':')[1] + ' |'
        for item in history['data']:
            if marker in (item.get(text) or ''):
                return 'PUBLISHED', numeric(item['id'])
        if state == 'FINISHED':
            endpoint = '/media_publish' if ig else '/threads_publish'
            result = self.api(self.id + endpoint, {'creation_id': container}, True)
            return 'PUBLISHED', numeric(result['id'])
        return state if state in ('ERROR', 'EXPIRED', 'NO_CONTAINER', 'UNAVAILABLE') else 'UNKNOWN', None

    def publish_hosted(self,url,caption,record_intent,record_container):
        if self.platform not in ('instagram','threads'): raise ValueError('Not a hosted destination')
        url=hosted(url); self.preflight()
        record_intent()
        is_ig=self.platform=='instagram'
        path='media' if is_ig else 'threads'
        params={'media_type':'REELS' if is_ig else 'VIDEO','video_url':url,
                'caption' if is_ig else 'text':caption}
        container=numeric(self.api(self.id+'/'+path,params,True)['id'])
        record_container(container)
        self.wait_container(container)
        return self.api(self.id+'/'+path+'_publish',{'creation_id':container},True)

    def publish_instagram(self,path,caption,record_intent,record_container):
        if self.platform!='instagram': raise ValueError('Not Instagram')
        self.preflight()
        data=Path(path).read_bytes()
        if not 0<len(data)<=100*1024*1024: raise ValueError('Invalid MP4 size')
        record_intent()
        result=self.api(self.id+'/media',{'media_type':'REELS','upload_type':'resumable','caption':caption},True)
        cid=numeric(result['id']);record_container(cid)
        uri=result['uri'];p=urlparse(uri)
        if p.scheme!='https' or p.netloc!='rupload.facebook.com' or not p.path.startswith('/ig-api-upload/'):
            raise RuntimeError('Unexpected upload URI')
        result=self.transport(uri,'POST',data,{'Authorization':'OAuth '+self.token,'offset':'0','file_size':str(len(data)),'Content-Type':'application/octet-stream'})
        if not result.get('success'): raise RuntimeError('Upload not confirmed')
        self.wait_container(cid)
        return self.api(self.id+'/media_publish',{'creation_id':cid},True)

    def publish_facebook(self,path,caption,record_intent,record_container):
        if self.platform!='facebook': raise ValueError('Not Facebook')
        self.preflight()
        video=Path(path); size=video.stat().st_size
        if not 0<size<=100*1024*1024: raise ValueError('Invalid MP4 size')
        record_intent()
        start=self.api(self.id+'/video_reels',{'upload_phase':'start'},True)
        vid=numeric(start['video_id']);record_container(vid)
        url=start['upload_url']; parsed=urlparse(url)
        if parsed.scheme!='https' or parsed.netloc!='rupload.facebook.com': raise RuntimeError('Unexpected upload endpoint')
        result=self.transport(url,'POST',video.read_bytes(),{'Authorization':'OAuth '+self.token,'offset':'0','file_size':str(size),'Content-Type':'application/octet-stream'})
        if not result.get('success'): raise RuntimeError('Upload not confirmed')
        return self.api(self.id+'/video_reels',{'upload_phase':'finish','video_id':vid,'video_state':'PUBLISHED','description':caption},True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('platform',choices=['facebook','instagram','threads'])
    args=parser.parse_args()
    print(json.dumps(Meta(args.platform).preflight()))
