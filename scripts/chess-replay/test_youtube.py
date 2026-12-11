import json
import os
import unittest
from unittest.mock import patch
from youtube import YouTube, CHANNEL, metadata, marker

class YouTubeTests(unittest.TestCase):
    def test_metadata(self):
        self.assertIn(marker('live:42'),metadata('live:42','opponent','win')['snippet']['description'])
        self.assertRaises(ValueError,marker,'bad')
    def client(self,channel=CHANNEL,items=None):
        def transport(url,method='GET',data=None,headers=None):
            if 'oauth2' in url: body={'access_token':'fake'}
            elif '/channels?' in url: body={'items':[{'id':channel,'contentDetails':{'relatedPlaylists':{'uploads':'test'}}}]}
            elif '/playlistItems?' in url: body={'items':[{'snippet':{'resourceId':{'kind':'youtube#video','videoId':'v'}}}]}
            elif '/videos?' in url: body={'items':items or []}
            else: raise AssertionError('Unexpected network operation')
            return {},json.dumps(body).encode()
        with patch.dict(os.environ,{f'YOUTUBE_{k}':'fake' for k in ('CLIENT_ID','CLIENT_SECRET','REFRESH_TOKEN')}):
            return YouTube(transport)
    def test_wrong_channel(self):
        with self.assertRaises(RuntimeError): self.client('wrong')
    def test_duplicate(self):
        c=self.client(items=[{'id':'v','snippet':{'description':marker('live:42')},'status':{'privacyStatus':'public'}}])
        self.assertEqual(c.preflight('live:42')['videoId'],'v')
    def test_new(self):
        self.assertEqual(self.client().preflight('live:42')['status'],'ready')
    def test_known_missing(self):
        with self.assertRaises(RuntimeError): self.client().preflight('live:189285891758')

if __name__=='__main__': unittest.main()
