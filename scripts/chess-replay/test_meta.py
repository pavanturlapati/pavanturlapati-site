import os
import unittest
from unittest.mock import patch
from meta import Meta, hosted

class MetaTests(unittest.TestCase):
    def test_hosted(self):
        self.assertRaises(ValueError,hosted,'https://www.youtube.com/watch?v=abc')
        self.assertEqual(hosted('https://example.org/video.mp4'),'https://example.org/video.mp4')
    def client(self,platform,transport):
        with patch.dict(os.environ,{platform.upper()+'_ACCESS_TOKEN':'fake',platform.upper()+'_ACCOUNT_ID':'123'}):
            return Meta(platform,transport)
    def test_account(self):
        m=self.client('facebook',lambda *a,**kw:{'id':'123','name':'Pavan T Music'})
        self.assertEqual(m.preflight()['status'],'connected')
    def test_wrong_account(self):
        m=self.client('threads',lambda *a,**kw:{'id':'444','username':'dpt4u56'})
        with self.assertRaises(RuntimeError): m.preflight()
    def test_hosted_intent_before_publish(self):
        calls=[]
        def transport(url,method='GET',data=None,headers=None):
            calls.append(method)
            if 'fields=id' in url:return {'id':'123','username':'dpt4u56'}
            if method=='POST' and url.endswith('/threads'):return {'id':'456'}
            if 'fields=status' in url:return {'status':'FINISHED'}
            if url.endswith('/threads_publish'):return {'id':'789'}
            raise AssertionError(url)
        m=self.client('threads',transport)
        result=m.publish_hosted('https://example.org/test.mp4','test',lambda:calls.append('intent'),lambda i:calls.append(i))
        self.assertEqual(result['id'],'789')
        self.assertEqual(calls,['GET','intent','POST','456','GET','POST'])
