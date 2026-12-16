"""Conservative, deterministic story hooks from Stockfish equity changes."""
def choose_hook(outcome, events):
    """Events carry ply, SAN, player (True for user), before/after equity,
    best (engine's preferred move), and mate (actual checkmate)."""
    if outcome not in ('WIN','LOSS','DRAW'): raise ValueError('Unknown outcome')
    emoji={'WIN':'😎','LOSS':'😩','DRAW':'🤝'}[outcome]
    fallback={'WIN':'I WON!','LOSS':'I LOST!','DRAW':'I DREW!'}[outcome]

    def make(headline,event=None,kind=None,punctuation='',face=None):
        move=event['san']+punctuation if event else ''
        return {'headline':headline,'move':move,'ply':event['ply'] if event else None,
                'kind':kind,'title':(face or emoji)+' '+headline+(' — '+move if move else '')}

    def loss(e): return e['before']-e['after'] if e['player'] else e['after']-e['before']
    errors=[e for e in events if not e['best'] and loss(e)>=0.15]
    def biggest(es): return max(es,key=lambda e:(loss(e),e['ply']),default=None)
    def annotate(e): return '??' if loss(e)>=0.28 else '?'
    mate=events[-1] if events and events[-1]['mate'] else None
    if outcome=='LOSS':
        reversal=biggest([e for e in errors if e['player'] and e['before']>=0.65 and e['after']<=0.35])
        if reversal: return make('From Winning to Losing',reversal,'My blunder',annotate(reversal),'🤯')
        critical=biggest([e for e in errors if e['player'] and e['after']<=0.35 and loss(e)>=0.28])
        if critical: return make('Why I Lost',critical,'My blunder','??')
        if mate and not mate['player']: return make('How I Lost',mate,'Opponent checkmate')
        turning=biggest([e for e in errors if e['player']])
        if turning: return make('I Lost — Turning Point',turning,'My mistake',annotate(turning))
    elif outcome=='WIN':
        critical=biggest([e for e in errors if not e['player'] and e['after']>=0.65 and loss(e)>=0.28])
        if critical: return make('I Won After This Blunder',critical,'Opponent blunder','??','😱')
        if mate and mate['player']: return make('What a Finish!',mate,'Checkmate','','🔥')
        turning=biggest([e for e in errors if not e['player'] and e['after']>=0.65])
        if turning: return make('How I Won',turning,'Opponent mistake',annotate(turning))
    else:
        saved=biggest([e for e in errors if not e['player'] and e['before']<=0.25 and e['after']>=0.40])
        if saved: return make('Saved by This Mistake',saved,'Opponent mistake',annotate(saved),'😅')
        key=biggest(errors)
        if key: return make('Draw — Turning Point',key,'My mistake' if key['player'] else 'Opponent mistake',annotate(key))
    return make(fallback)
