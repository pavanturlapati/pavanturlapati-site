"""Meta publishing primitives. CLI is read-only; production calls require durable intent."""
import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlencode,urlparse
from urllib.request import Request,urlopen
from urllib.error import HTTPError

GRAPH='https://graph.facebook.com/v27.0/'
THREADS='https://graph.threads.net/v1.0/'

def request(url,method='GET',data=None,headers=None):
    try:
        with urlopen(Request(url,data=data,headers=headers or {},method=method),timeout=120) as r:
            return json.loads(r.read())
    except HTTPError as e:
        # Never print tokens, raw response, or upload URLs.
        raise RuntimeError(f'Meta HTTP {e.code}; reconcile before retry') from None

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
        return self.transport(self.base+path+('?' + form if form else ''),headers=headers)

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
        for _ in range(20):
            state=self.api(numeric(container),{'fields':field}).get(field)
            if state=='FINISHED': return
            if state in ('ERROR','EXPIRED','PUBLISHED'): raise RuntimeError('Container requires reconciliation: '+state)
            sleep(6)
        raise RuntimeError('Container not ready; reconcile before retry')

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
