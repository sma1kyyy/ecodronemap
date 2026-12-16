// Grid simulation only. No telemetry, motor commands or network dependencies.
class Survey {
  constructor(w,h,home) {
    this.w=w;this.h=h;this.home=this.at=home;this.dir=0;
    this.known=new Map([[home,true]]);
    this.visited=new Set([home]);this.track=[home];
    this.mode='survey';this.steps=0;this.turns=0;this.changes=0;
  }
  neighbor(p,d){
    const x=p%this.w+[0,1,0,-1][d],y=Math.floor(p/this.w)+[-1,0,1,0][d];
    return x<0||x>=this.w||y<0||y>=this.h?-1:y*this.w+x;
  }
  // Breadth-first search through observed free space only.
  route(goal){
    const q=[this.at],prev=new Map([[this.at,null]]);
    for(const p of q){
      if(goal(p)){
        const path=[];
        for(let i=p;i!==this.at;i=prev.get(i))path.push(i);
        return path.reverse();
      }
      for(let j=0;j<4;j++){
        const n=this.neighbor(p,(this.dir+j)%4);
        if(this.known.get(n)&&!prev.has(n)){prev.set(n,p);q.push(n)}
      }
    }
    return null;
  }
  aim(d){
    if(d===this.dir)return false;
    this.dir=(this.dir+((d-this.dir+4)%4===3?3:1))%4;
    this.turns++;return true;
  }
  tick(sense){
    if(this.mode==='done')return;
    if(this.mode==='blocked')this.mode='return';
    const front=this.neighbor(this.at,this.dir);
    if(front!==-1){
      const free=sense(front);
      if(typeof free!=='boolean'){this.mode='lost';return}
      if(this.known.get(front)===true&&!free)this.changes++;
      this.known.set(front,free);
    }
    if(this.mode==='lost')return;
    let path;
    if(this.mode==='survey'){
      const unknown=p=>[0,1,3,2].map(j=>(this.dir+j)%4).find(d=>{
        const n=this.neighbor(p,d);return n!==-1&&!this.known.has(n)
      });
      // Keep heading across an open strip. Revisit junctions to inspect side passages.
      if(this.known.get(front)&&!this.visited.has(front))path=[front];
      else {
        const d=unknown(this.at);
        if(d!==undefined){this.aim(d);return}
        path=this.route(p=>!this.visited.has(p)||unknown(p)!==undefined);
        if(!path)this.mode='return';
      }
    }
    if(this.mode==='return'){
      path=this.route(p=>p===this.home);
      if(!path){this.mode='blocked';return}
      if(!path.length){this.mode='done';return}
    }
    const next=path[0];
    const d=[0,1,2,3].find(k=>this.neighbor(this.at,k)===next);
    if(this.aim(d))return;
    if(next!==front||!this.known.get(front))throw Error('Unverified move');
    this.at=next;this.visited.add(next);this.track.push(next);this.steps++;
  }
}
if(typeof module!=='undefined')module.exports=Survey;
