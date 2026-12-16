"""Full-game replay renderer. No network, posting, or production side effects."""
import argparse
import functools
import io
import json
import math
import subprocess
from pathlib import Path

from story_hook import choose_hook

import chess
import chess.engine
import chess.pgn
import chess.svg
import cairosvg
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,S,X,Y = 720,1280,24,86,16,272
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
@functools.lru_cache(maxsize=32)
def font(size):
    return ImageFont.truetype(FONT,size)

def center(draw,y,text,size=32,color='white'):
    while size>15 and draw.textlength(text,font=font(size))>W-48:
        size-=1
    draw.text((W//2,y),text,font=font(size),fill=color,anchor='mm')

def read_game(path,user):
    with open(path,encoding='utf-8-sig') as stream:
        game=chess.pgn.read_game(stream)
    if not game or game.errors or game.headers.get('Result') not in ('1-0','0-1','1/2-1/2'):
        raise ValueError('Expected a valid completed game')
    if not any(game.headers[c].casefold()==user.casefold() for c in ('White','Black')):
        raise ValueError('Player is not part of this game')
    return game

def analyze(game,engine_path,depth):
    boards=[game.board()]
    for move in game.mainline_moves():
        b=boards[-1].copy()
        b.push(move)
        boards.append(b)
    scores=[]; best=[]
    with chess.engine.SimpleEngine.popen_uci(engine_path) as engine:
        engine.configure({'Threads':1,'Hash':32})
        for b in boards:
            if b.is_game_over():
                result=b.outcome()
                scores.append(chess.engine.Mate(0) if result.winner==chess.BLACK else chess.engine.MateGiven if result.winner==chess.WHITE else chess.engine.Cp(0))
                best.append(None)
            else:
                info=engine.analyse(b,chess.engine.Limit(depth=depth))
                scores.append(info['score'].white())
                best.append(info.get('pv',[None])[0])
    return boards,scores,best

def equity(score):
    cp=score.score(mate_score=10000)
    return 1/(1+math.exp(-max(-10000,min(10000,cp))*0.00368208))

def highlights(boards,scores,best,moves):
    candidates=[]
    for i,move in enumerate(moves):
        sign=1 if boards[i].turn else -1
        drop=sign*(equity(scores[i])-equity(scores[i+1]))
        if drop>=0.15 and best[i] and best[i]!=move:
            candidates.append((drop,i+1,'BLUNDER' if drop>=0.28 else 'TURNING POINT'))
    chosen={}
    for drop,ply,label in sorted(candidates,reverse=True):
        if all(abs(ply-other)>2 for other in chosen):
            chosen[ply]=label
        if len(chosen)==3: break
    return chosen

def timeline(moves,highlights):
    frames=[(0,48)]
    for ply in range(1,len(moves)+1):
        frames.append((ply,48 if ply in highlights else 20 if ply-1 in highlights else 8))
    frames.append((len(moves),72))
    return frames

def format_score(score):
    if score.is_mate():
        return '#'+str(score.mate()) if score.mate() else 'Mate'
    return f'{score.score()/100:+.1f}'

def render(game,user,engine,depth,output):
    boards,scores,best=analyze(game,engine,depth)
    moves=list(game.mainline_moves())
    if not moves: raise ValueError('Empty game')
    white=game.headers['White'].casefold()==user.casefold()
    result=game.headers['Result']
    outcome='DRAW' if result=='1/2-1/2' else 'WIN' if (result=='1-0')==white else 'LOSS'
    events=[{'ply':i+1,'san':boards[i].san(move),'player':boards[i].turn==white,
             'before':equity(scores[i] if white else -scores[i]),
             'after':equity(scores[i+1] if white else -scores[i+1]),
             'best':best[i] is None or best[i]==move,'mate':boards[i+1].is_checkmate()}
            for i,move in enumerate(moves)]
    hook=choose_hook(outcome,events)
    critical=highlights(boards,scores,best,moves)
    if hook['ply'] is not None:
        p=hook['ply']
        label='CHECKMATE' if events[p-1]['mate'] else 'BLUNDER' if hook['move'].endswith('??') else 'TURNING POINT'
        critical={p:label,**dict([(k,v) for k,v in critical.items() if abs(k-p)>2][:2])}
    scenes=timeline(moves,critical)
    total=sum(n for _,n in scenes)
    sprites={}
    for color in (True,False):
        for kind in range(1,7):
            p=chess.Piece(kind,color)
            sprites[p.symbol()]=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=chess.svg.piece(p).encode(),output_width=S,output_height=S))).convert('RGBA')
    def xy(square):
        f,r=chess.square_file(square),chess.square_rank(square)
        return X+(f if white else 7-f)*S,Y+(7-r if white else r)*S
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=output.with_suffix('.partial.mp4')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','128k','-shortest','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    tick=0
    try:
        for j,(ply,count) in enumerate(scenes):
            final=j==len(scenes)-1
            board=boards[ply]; previous=boards[max(0,ply-1)]
            move=moves[ply-1] if ply else None
            label=outcome if final else 'GAME ON' if not ply else critical.get(ply,'OPPONENT RESPONSE' if ply-1 in critical and previous.turn!=white else 'REPLAY')
            if not final and board.is_checkmate(): label='CHECKMATE'
            accent='#ff6978' if ply in critical and not final else '#6ee7ae'
            if final: accent={'WIN':'#6ee7ae','LOSS':'#ff6978','DRAW':'#f5d36c'}[outcome]
            for k in range(count):
                image=Image.new('RGB',(W,H),'#101b2b'); d=ImageDraw.Draw(image)
                title=hook['headline'].upper()
                title_color={'WIN':'#6ee7ae','LOSS':'#ff6978','DRAW':'#f5d36c'}[outcome]
                d.ellipse((330,18,390,78),fill='#f5d36c')
                for ex in (347,373): d.ellipse((ex-3,36,ex+3,43),fill='#30271d')
                if outcome=='WIN': d.arc((344,40,376,65),0,180,fill='#30271d',width=4)
                elif outcome=='LOSS': d.arc((344,52,376,73),180,360,fill='#30271d',width=4)
                else: d.line((349,57,371,57),fill='#30271d',width=4)
                center(d,117,title,60,title_color)
                reaction={'BLUNDER':'BLUNDER!','TURNING POINT':'TURNING POINT!','CHECKMATE':'CHECKMATE!'}
                if not ply or final:
                    subtitle=hook['move']+('  ·  '+hook['kind'].upper() if hook['kind'] else '')
                elif ply==hook['ply']:
                    subtitle=hook['move']+'  ·  '+hook['kind'].upper()
                else:
                    subtitle=reaction.get(label,'') or hook['move']
                center(d,190,subtitle,42,accent)
                center(d,241,result if final else f'{previous.fullmove_number}  •  {previous.san(move)}' if move else '',27,'#d5e2ef')
                for r in range(8):
                    for f in range(8):
                        d.rectangle((X+f*S,Y+r*S,X+(f+1)*S,Y+(r+1)*S),fill='#f0e5cf' if (r+f)%2==0 else '#79988a')
                if move and not final:
                    for sq in (move.from_square,move.to_square):
                        x,y=xy(sq); d.rectangle((x+2,y+2,x+S-2,y+S-2),outline=accent,width=5)
                q=min(1,(k+1)/max(1,min(count,8)))
                if move and not final and q<1 and not previous.is_castling(move) and not move.promotion and not previous.is_en_passant(move):
                    pieces=previous.piece_map(); p=pieces.pop(move.from_square); pieces.pop(move.to_square,None)
                    for sq,piece in pieces.items(): image.paste(sprites[piece.symbol()],xy(sq),sprites[piece.symbol()])
                    a,b=xy(move.from_square); c,e=xy(move.to_square)
                    image.paste(sprites[p.symbol()],(round(a+(c-a)*q),round(b+(e-b)*q)),sprites[p.symbol()])
                else:
                    for sq,piece in board.piece_map().items(): image.paste(sprites[piece.symbol()],xy(sq),sprites[piece.symbol()])
                score=scores[ply] if white else -scores[ply]
                before=scores[max(0,ply-1)] if white else -scores[max(0,ply-1)]
                center(d,987,'MY EVAL  '+(format_score(before)+' → ' if ply in critical and not final else '')+format_score(score),28,accent)
                d.rounded_rectangle((56,1022,664,1042),10,fill='#ff6978')
                d.rounded_rectangle((56,1022,max(57,56+608*equity(score)),1042),10,fill='#6ee7ae')
                if ply in critical and best[ply-1] and best[ply-1]!=move and not final:
                    center(d,1080,'Better move: '+previous.san(best[ply-1]),26,'#6ee7ae')
                else: center(d,1080,f'{ply} / {len(moves)} plies',25,'#a9bacb')
                if final:
                    center(d,1130,'Full game analysis',28)
                    center(d,1180,'pavanturlapati.com/hobbies/chess/',25,'#6ee7ae')
                d.rounded_rectangle((56,1230,664,1240),5,fill='#304459')
                d.rounded_rectangle((56,1230,56+608*(tick+k+1)/total,1240),5,fill='#6ee7ae')
                proc.stdin.write(image.tobytes())
            tick+=count
        proc.stdin.close()
        if proc.wait()!=0: raise RuntimeError('FFmpeg failed')
        temp.replace(output)
    except BaseException:
        proc.kill(); proc.wait(); temp.unlink(missing_ok=True); raise
    return {'outcome':outcome,'plies':len(moves),'highlights':critical,'hook':hook,'duration':total/FPS,'output':str(output)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('pgn'); p.add_argument('--user',default='ptspam')
    p.add_argument('--engine',default='/usr/games/stockfish')
    p.add_argument('--depth',type=int,default=12)
    p.add_argument('--output',default='replay.mp4')
    a=p.parse_args()
    print(json.dumps(render(read_game(a.pgn,a.user),a.user,a.engine,a.depth,a.output)))

if __name__=='__main__': main()
