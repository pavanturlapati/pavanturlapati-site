import json
import os
import unittest
from unittest.mock import patch
from youtube import YouTube, CHESS_HANDLE, MUSIC_CHANNEL_ID, metadata, marker

CHANNEL='UC_TEST_CHESS'

class YouTubeTests(unittest.TestCase):
    def test_metadata(self):
        self.assertIn(marker('live:42'),metadata('live:42','opponent','win')['snippet']['description'])
        self.assertRaises(ValueError,marker,'bad')
    def test_story_title(self):
        p=metadata('live:42','opponent','loss',title='😩 Why I Lost — Qb5??')
        self.assertEqual(p['snippet']['title'],'😩 Why I Lost — Qb5??')
        self.assertIn(marker('live:42'),p['snippet']['description'])
    def client(self,channel=CHANNEL,items=None,expected=CHANNEL):
        def transport(url,method='GET',data=None,headers=None):
            if 'oauth2' in url: body={'access_token':'fake'}
            elif '/channels?' in url:
                if 'forHandle=' in url: body={'items':[{'id':expected}]}
                else: body={'items':[{'id':channel,'contentDetails':{'relatedPlaylists':{'uploads':'test'}}}]}
            elif '/playlistItems?' in url: body={'items':[{'snippet':{'resourceId':{'kind':'youtube#video','videoId':'v'}}}]}
            elif '/videos?' in url: body={'items':items or []}
            else: raise AssertionError('Unexpected network operation')
            return {},json.dumps(body).encode()
        with patch.dict(os.environ,{'CHESS_YOUTUBE_CLIENT_ID':'fake','CHESS_YOUTUBE_CLIENT_SECRET':'fake','CHESS_YOUTUBE_REFRESH_TOKEN':'fake'}):
            return YouTube(transport)
    def test_wrong_channel(self):
        with self.assertRaises(RuntimeError): self.client('wrong')
    def test_music_channel_always_blocked(self):
        with self.assertRaises(RuntimeError): self.client(MUSIC_CHANNEL_ID,expected=MUSIC_CHANNEL_ID)
    def test_no_fallback_to_music_client(self):
        with patch.dict(os.environ,{'YOUTUBE_CLIENT_ID':'music','YOUTUBE_CLIENT_SECRET':'music','CHESS_YOUTUBE_CLIENT_ID':'','CHESS_YOUTUBE_CLIENT_SECRET':'','CHESS_YOUTUBE_REFRESH_TOKEN':'fake'}):
            with self.assertRaises(RuntimeError): YouTube(lambda *a,**k: self.fail('Should not contact API'))
    def test_no_fallback_to_music_token(self):
        with patch.dict(os.environ,{'CHESS_YOUTUBE_CLIENT_ID':'fake','CHESS_YOUTUBE_CLIENT_SECRET':'fake','YOUTUBE_REFRESH_TOKEN':'music','CHESS_YOUTUBE_REFRESH_TOKEN':''}):
            with self.assertRaises(RuntimeError): YouTube(lambda *a,**k: self.fail('Should not contact API'))
    def test_duplicate(self):
        c=self.client(items=[{'id':'v','snippet':{'description':marker('live:42')},'status':{'privacyStatus':'public'}}])
        self.assertEqual(c.preflight('live:42')['videoId'],'v')
    def test_new(self):
        self.assertEqual(self.client().preflight('live:42')['status'],'ready')
    def test_known_missing(self):
        with self.assertRaises(RuntimeError): self.client().preflight('live:189285891758')

if __name__=='__main__': unittest.main()
