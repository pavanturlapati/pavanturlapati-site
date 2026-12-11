import unittest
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
