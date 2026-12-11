import tempfile
import unittest
from pathlib import Path
import chess
import chess.engine
from render import read_game, highlights, timeline, render

PGN='''[White "ptspam"]
[Black "opponent"]
[Result "0-1"]

1. f3 e5 2. g4 Qh4# 0-1
'''

class ReplayTests(unittest.TestCase):
    def test_timeline(self):
        self.assertEqual(timeline([1,2,3],{2:'BLUNDER'}),[(0,48),(1,8),(2,48),(3,20),(3,72)])

    def test_real_engine_and_video(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'game.pgn'; p.write_text(PGN)
            game=read_game(p,'ptspam')
            for user,outcome in [('ptspam','LOSS'),('opponent','WIN')]:
                result=render(game,user,'/usr/games/stockfish',10,Path(folder)/(user+'.mp4'))
                self.assertEqual(result['outcome'],outcome)
                self.assertEqual(result['plies'],4)
                self.assertTrue(result['highlights'])
            p.write_text(PGN.replace('[Result "0-1"]','[Result "1/2-1/2"]').replace('Qh4# 0-1','Nc6 1/2-1/2'))
            game=read_game(p,'ptspam')
            result=render(game,'ptspam','/usr/games/stockfish',10,Path(folder)/'draw.mp4')
            self.assertEqual(result['outcome'],'DRAW')

if __name__=='__main__': unittest.main()
