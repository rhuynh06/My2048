import {choose,directions,loadModel,evaluator} from '../frontend/src/ai/policy';
import {moveGrid} from '../frontend/src/game/logic';
import {getBestMoveFromAI} from '../frontend/src/utils/api';

async function run() {
 const bytes=async path=>(await fetch(path)).arrayBuffer();
 const [games,cases,rng,full,small]=await Promise.all([
   fetch('games.json').then(x=>x.json()),fetch('cases.json').then(x=>x.json()),
   bytes('rng.bin'),bytes('ntuple.bin'),bytes('models/ntuple-f16-v1.bin')]);
 const tape=new Uint32Array(rng), floats=new Float32Array(full,168);
 const model=evaluator(new Uint8Array(full,8,160), index=>floats[index]);
 const compressed=loadModel(small);
 const stats={matches:0,actions:0,halfMatches:0,wins:[0,0],score:[0,0],fallbackMatches:0,times:{}};
 for(const [board,allowed] of cases) if(allowed.includes(choose(board)))stats.fallbackMatches++;
 const sample=[];
 for(const [seed,moves,score,max] of games) {
  for(const [k,policy] of [model,compressed].entries()){
   let grid=Array.from({length:4},()=>[0,0,0,0]);
   let pos=(seed-10000)*50000,points=0,i=0;
   function spawn(){
    const empty=grid.flat().flatMap((v,j)=>v?[]:[j]);
    let pick;
    do { pick=tape[pos++]>>>Math.clz32(empty.length); } while(pick>=empty.length);
    const id=empty[pick];
    const random=((tape[pos++]>>>5)*67108864+(tape[pos++]>>>6))/9007199254740992;
    if(pos>(seed-9999)*50000)throw Error('tape exhausted');
    grid[id>>2][id%4]=random<.9?2:4;
   }
   spawn();spawn();
   for(;;){
    const action=choose(grid,policy);
    if(!action)break;
    if(!k){
     stats.actions++;
     if(action===directions[Number(moves[i])])stats.matches++;else throw Error('mismatch '+seed+' '+i);
     if(choose(grid,compressed)===action)stats.halfMatches++;
     if(i===100)sample.push(grid.map(row=>[...row]));
    }
    const result=moveGrid(grid,action);
    grid=result.newGrid;points+=result.scoreGained;i++;spawn();
   }
   if(!k && (points!==score||Math.max(...grid.flat())!==max||moves.length!==i))throw Error('score mismatch');
   stats.wins[k]+=Number(Math.max(...grid.flat())>=2048);stats.score[k]+=points;
  }
 }
 for(const boards of [sample,cases.slice(0,100).map(x=>x[0]),cases.slice(100).map(x=>x[0])]){
  const times=[];
  for(const grid of [boards[0],...boards]){
   const start=performance.now();
   const action=await getBestMoveFromAI(grid);
   times.push(performance.now()-start);
   if(!action||action!==choose(grid,compressed))throw Error('worker mismatch');
  }
  const first=times.shift();times.sort((a,b)=>a-b);
  stats.times[boards[0].length]={first,p95:times[94],max:times[99]};
 }
 return stats;
}
window.run=run;
