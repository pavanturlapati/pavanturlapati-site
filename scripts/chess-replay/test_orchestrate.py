import unittest
import time
from threading import Barrier, Lock
from contextlib import contextmanager
from unittest.mock import patch
from copy import deepcopy
from pathlib import Path
import orchestrate as o
from orchestrate import initial, update_manifest, result_for
class OrchestrationTests(unittest.TestCase):
    def test_seed(self):
        m=[{'gameId':'live:1','videoId':'abcdefghijk','ended':20}]
        s=initial(m)
        self.assertEqual(s['watermark'],21)
        self.assertEqual(s['games']['live:1']['destinations']['youtube'],'published')
    def test_latest(self):
        m=[{'gameId':'live:1','ended':10},{'gameId':'live:2','ended':20}]
        self.assertEqual([v['gameId'] for v in update_manifest(m,{'gameId':'live:3','ended':15})],['live:2','live:3'])
    def test_old_retry(self):
        m=[{'gameId':'live:1','ended':10},{'gameId':'live:2','ended':20}]
        self.assertEqual(update_manifest(m,{'gameId':'live:3','ended':5}),list(reversed(m)))
    def test_draw(self):
        self.assertEqual(result_for({'white':{'username':'ptspam','result':'agreed'},'black':{'username':'other'}}),('other','draw'))

@contextmanager
def fake_stage(video,key):
    yield 'https://example.invalid/video.mp4'


class ParallelPublishingTests(unittest.TestCase):
    def setup_fake(self,platforms,fail=None,fail_before_intent=False):
        record={'destinations':{p:'pending' for p in platforms}}
        snapshots=[]
        active=Lock()
        barrier=Barrier(len(platforms))
        def persist(message):
            # All calls, including YouTube manifest writes, must be serialized.
            self.assertTrue(active.acquire(blocking=False),'Overlapping journal writes')
            try:
                time.sleep(0.002)
                snapshots.append(deepcopy(record))
            finally:
                active.release()
        def finalize(key,r,item):
            r['videoId']=item['videoId']
            r['destinations']['youtube']='published'
            persist('YouTube receipt')
        def upload(platform,intent,container=None):
            if platform==fail and fail_before_intent:
                raise RuntimeError('preflight failure')
            intent()
            # None can finish until all workers have entered upload.
            barrier.wait(timeout=5)
            self.assertEqual(record['destinations'][platform],'uncertain')
            if platform==fail: raise RuntimeError('ambiguous write')
            if container: container('123')
            return {'id':'123','success':True,'videoId':'abc','privacy':'public'}
        class FakeYouTube:
            def upload(self,key,video,payload,intent):
                return upload('youtube',intent)
        class FakeMeta:
            def __init__(self,platform): self.platform=platform
            def publish_facebook(self,video,caption,intent,container):
                return upload(self.platform,intent,container)
            publish_instagram=publish_facebook
            publish_hosted=publish_facebook
        return record,snapshots,persist,finalize,FakeYouTube,FakeMeta

    def invoke(self,record,persist,finalize,yt,meta):
        with patch.object(o,'YouTube',yt),patch.object(o,'Meta',meta),patch.object(o,'stage',fake_stage):
            return o.publish_destinations('live:10',record,Path('unused.mp4'),'caption','other','win',persist,finalize)

    def test_all_four_overlap_and_durable_receipts(self):
        r,s,p,f,y,m=self.setup_fake(('youtube','facebook','instagram','threads'))
        self.assertEqual(self.invoke(r,p,f,y,m),[])
        self.assertTrue(all(v=='published' for v in r['destinations'].values()))
        self.assertEqual(r['videoId'],'abc')
        self.assertEqual(set(r['platformIds']),{'facebook','instagram','threads'})
        for platform in r['destinations']:
            values=[snap['destinations'][platform] for snap in s]
            self.assertIn('uncertain',values)
            self.assertLess(values.index('uncertain'),values.index('published'))

    def test_one_error_does_not_block_others_or_repeat_published(self):
        r,s,p,f,y,m=self.setup_fake(('youtube','facebook','instagram','threads'),fail='instagram')
        self.assertEqual(self.invoke(r,p,f,y,m),[('live:10','instagram')])
        self.assertEqual(r['destinations']['instagram'],'uncertain')
        self.assertTrue(all(r['destinations'][d]=='published' for d in ('youtube','facebook','threads')))
        # Second run skips both published and uncertain destinations.
        self.assertEqual(self.invoke(r,p,f,y,m),[])

    def test_pending_only_is_retried(self):
        r,s,p,f,y,m=self.setup_fake(('instagram',))
        r['destinations'].update(youtube='published',facebook='published',threads='uncertain')
        self.assertEqual(self.invoke(r,p,f,y,m),[])
        self.assertEqual(r['destinations']['instagram'],'published')
        self.assertEqual(r['destinations']['threads'],'uncertain')

    def test_persistence_failure_blocks_all_new_intents(self):
        r={'destinations':{p:'pending' for p in ('youtube','facebook','instagram','threads')}}
        admitted=[]
        class NoUploadYT:
            def upload(self,key,video,payload,intent):
                intent()
                admitted.append('youtube')
        class NoUploadMeta:
            def __init__(self,platform): self.platform=platform
            def publish_facebook(self,video,caption,intent,container):
                intent()
                admitted.append(self.platform)
            publish_instagram=publish_facebook
            publish_hosted=publish_facebook
        def fail(message): raise OSError('journal not writable')
        with self.assertRaises(o.PersistenceError):
            self.invoke(r,fail,None,NoUploadYT,NoUploadMeta)
        self.assertEqual(admitted,[])
