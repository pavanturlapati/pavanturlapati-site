import unittest
from story_hook import choose_hook

def event(ply,san,player,before,after,best=False,mate=False):
    return dict(ply=ply,san=san,player=player,before=before,after=after,best=best,mate=mate)

class HookTests(unittest.TestCase):
    def test_loss_reversal(self):
        h=choose_hook('LOSS',[event(9,'Qb5',True,.80,.20)])
        self.assertEqual(h['title'],'🤯 From Winning to Losing — Qb5??')
        self.assertEqual(h['ply'],9)
    def test_loss_blunder(self):
        self.assertEqual(choose_hook('LOSS',[event(7,'Qb5',True,.52,.14)])['title'],'😩 Why I Lost — Qb5??')
    def test_opponent_blunder(self):
        h=choose_hook('WIN',[event(12,'Rd8',False,.32,.78)])
        self.assertEqual(h['kind'],'Opponent blunder')
        self.assertEqual(h['title'],'😱 I Won After This Blunder — Rd8??')
    def test_real_checkmate(self):
        self.assertEqual(choose_hook('WIN',[event(19,'Qh7#',True,.99,1,best=True,mate=True)])['title'],'🔥 What a Finish! — Qh7#')
    def test_draw_saved(self):
        self.assertEqual(choose_hook('DRAW',[event(24,'Qc7',False,.10,.49)])['title'],'😅 Saved by This Mistake — Qc7??')
    def test_no_fake_claim(self):
        self.assertEqual(choose_hook('WIN',[event(3,'Nf3',True,.51,.52,best=True)])['title'],'😎 I WON!')
        self.assertEqual(choose_hook('DRAW',[])['title'],'🤝 I DREW!')
    def test_correct_side(self):
        self.assertNotIn('Why I Lost',choose_hook('LOSS',[event(6,'Qb5',False,.10,.70)])['title'])
    def test_best_move_not_called_blunder(self):
        self.assertEqual(choose_hook('LOSS',[event(4,'Qb5',True,.80,.20,best=True)])['title'],'😩 I LOST!')
