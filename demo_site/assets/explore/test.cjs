const Survey=require('./planner.js'),assert=require('node:assert/strict');
let seed=123,steps=0;
function run(s,wall){
 for(let i=0;i<20000;i++){
  const p=s.at,dir=s.dir;
  s.tick(n=>!wall.has(n));
  assert(!wall.has(s.at));
  if(p!==s.at){assert.equal(dir,s.dir);assert.equal(s.at,s.neighbor(p,dir));steps++}
  if(['done','blocked'].includes(s.mode))return
 }
 throw Error('timeout')
}
for(let t=0;t<500;t++){
 const w=4+t%21,h=5+t%13,home=Math.floor(w*h/2),wall=new Set(),s=new Survey(w,h,home);
 for(let i=0;i<w*h;i++)if(i!==home&&(seed=seed*16807%2147483647)%100<t%56)wall.add(i);
 const reachable=new Set([home]);
 for(const p of reachable)for(const n of [p-w,p+w,...(p%w?[p-1]:[]),...(p%w<w-1?[p+1]:[])])
 if(n>=0&&n<w*h&&!wall.has(n))reachable.add(n);
 run(s,wall);assert.equal(s.mode,'done');assert.equal(s.at,home);assert.deepEqual(s.visited,reachable);
}
for(const alternate of [true,false]){
 const s=new Survey(5,2,0);s.dir=1;
 for(let i=0;i<4;i++)s.tick(()=>true);
 if(alternate)for(let i=5;i<10;i++)s.known.set(i,true);
 s.mode='return';run(s,new Set([2]));
 assert.equal(s.mode,alternate?'done':'blocked');assert.equal(s.changes,1);
 if(alternate)assert.equal(s.at,0)
}
const s=new Survey(3,3,4);s.tick(()=>null);assert.equal(s.mode,'lost');assert.equal(s.steps,0);
console.log('500 maps, detour, blocked, lost sensor OK',steps)
