import json, random
from pathlib import Path
from logic.ntuple.agent import NTupleAgent
from logic.game import ACTIONS,Game2048,apply_action
from logic.search import ExpectimaxAgent
from logic.search.heuristics import PositionalWeights
root=Path(__file__).parent/'outputs'
root.mkdir(exist_ok=True)
path=root/'ntuple.bin'
with (root/'rng.bin').open('wb') as tape:
 for seed in range(10000,10100):
  tape.write(random.Random(seed).randbytes(200000))
agent=NTupleAgent(path)
cases=[]
for size in (3,5):
 search=ExpectimaxAgent(seed=7,positional=PositionalWeights())
 game=Game2048(size,seed=7)
 for i in range(100):
  board=game.board
  legal=game.legal_actions()
  scores={a:search._chance_value(apply_action(board,a)[0],0) for a in legal}
  cases.append([board.tolist(),[a for a,v in scores.items() if abs(v-max(scores.values()))<1e-8]])
  _,_,done,_=game.step(max(scores,key=scores.get))
  if done: game.reset()
(root/'cases.json').write_text(json.dumps(cases))
results=[]
for seed in range(10000,10100):
 game=Game2048(seed=seed)
 moves=''
 while True:
  a=agent.choose_action(game.board,game.legal_actions())
  moves+=str(ACTIONS.index(a))
  _,_,done,_=game.step(a)
  if done: break
 results.append([seed,moves,game.score,int(game.board.max())])
(root/'games.json').write_text(json.dumps(results))
print(len(results),sum(len(x[1]) for x in results))
