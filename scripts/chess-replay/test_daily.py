import unittest
from daily import discover, pending, seed

def game(i,t):
    return {'url':f'https://www.chess.com/game/live/{i}','rules':'chess','pgn':'fixture',
            'end_time':t,'white':{'username':'ptspam'},'black':{'username':'opponent'}}

class SelectionTests(unittest.TestCase):
    def test_four_destinations_only(self):
        state=discover(seed(10),[game(1,11)],20)
        self.assertEqual(set(state['games']['live:1']['destinations']),{'youtube','facebook','instagram','threads'})
    def test_empty(self):
        self.assertEqual(pending(discover(seed(10),[],20)),[])
    def test_one_and_rerun(self):
        state=discover(seed(10),[game(1,11)],20)
        self.assertEqual(pending(state),['live:1'])
        state['games']['live:1']['destinations'].update(youtube='published',facebook='published',instagram='published',threads='published')
        self.assertEqual(pending(discover(state,[game(1,11)],30)),[])
    def test_latest_two_and_skip(self):
        state=discover(seed(10),[game(1,11),game(2,12),game(3,13)],20)
        self.assertEqual(set(pending(state)),{'live:2','live:3'})
        self.assertEqual(state['games']['live:1']['selection'],'skipped')
    def test_pending_retry(self):
        state=discover(seed(10),[game(1,11)],20)
        state['games']['live:1']['destinations']['youtube']='retryable'
        self.assertEqual(pending(discover(state,[],30)),['live:1'])
    def test_uncertain_not_reposted(self):
        state=discover(seed(10),[game(1,11)],20)
        state['games']['live:1']['destinations'].update(youtube='uncertain',facebook='uncertain',instagram='uncertain',threads='uncertain')
        self.assertEqual(pending(state),[])
    def test_seed_excludes_history(self):
        self.assertEqual(pending(discover(seed(20),[game(1,19)],30)),[])
    def test_duplicate_and_boundary(self):
        state=discover(seed(10),[game(1,10),game(1,10)],20)
        self.assertEqual(len(state['games']),1)
    def test_two_max_even_with_backlog(self):
        state=discover(seed(10),[game(1,11),game(2,12)],20)
        state=discover(state,[game(3,21),game(4,22)],30)
        self.assertEqual(len(pending(state)),2)

if __name__=='__main__': unittest.main()
