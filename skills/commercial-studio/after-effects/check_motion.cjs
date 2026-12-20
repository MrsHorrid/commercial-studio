// Node 18+. No Adobe installation required. Only numerical routines are called here.
"use strict";
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict"),path=require("node:path");
const read=f=>fs.readFileSync(path.join(__dirname,f),"utf8");
const ctx={};vm.createContext(ctx);
vm.runInContext(read("Studio.jsxinc")+"\n"+read("Motion.jsxinc"),ctx);
new vm.Script(read("Match Cut.jsx").replace(/^\s*#(?:include|target).*$/gm,""));
const M=ctx.StudioMotion;
let worst=0,n=0;
function near(x,y){
    const d=Math.abs(x-y);worst=Math.max(worst,d);
    assert(d<1e-7,"Expected "+x+" near "+y);
}
for(const [w,h] of [[1920,1080],[1080,1920],[1080,1080],[1440,1080]]){
 for(const fps of [24,24000/1001,25,30,60]){
  for(const cut of [4,10,26]){
   for(const speed of [[0,0,0],[2,-6,4],[-5,7,-2.6],[8.5,4,.4]]){
    const o={w,h,fps,n:48,cut,start:1,end:44,from:[w/2-80,h/2,620],seam:[w/2,h/2,690],to:[w/2+48,h/2,700],speed};
    const p=M.path(o);
    assert.equal(p.length,48);
    for(let axis=0;axis<3;axis++){
       near(p[0][axis],o.from[axis]);near(p[47][axis],o.to[axis]);
       for(let t=cut-1;t<=cut+1;t++)near(p[t][axis]-p[t-1][axis],speed[axis]);
    }
    const src=(sw,sh)=>({hasVideo:true,width:sw,height:sh,pixelAspect:1,duration:5});
    const a={source:src(2400,2160),key:[1200,1080,400]};
    const b={source:src(1260,1440),key:p.slice(cut).map((_,i)=>[610+i,740,205+i*.5])};
    for(const [info,start,end] of [[a,0,cut],[b,cut,48]]){
        const poses=M.samples(info,start,end,p,o);
        poses.forEach((pose,i)=>{
            const q=p[i+start],r=Array.isArray(info.key[0])?info.key[i]:info.key;
            near(q[0],pose.pos[0]+(r[0]-info.source.width/2)*pose.scale/100);
            near(q[1],pose.pos[1]+(r[1]-info.source.height/2)*pose.scale/100);
            near(q[2],r[2]*pose.scale/100);
            assert(pose.margin>=2);
            const world=[320,411,-19], span=425, zoom=1450,c=M.solveCamera(w,h,zoom,world,span,q);
            const z=zoom/(world[2]-c[2]);
            near(q[0],w/2+(world[0]-c[0])*z);near(q[1],h/2+(world[1]-c[1])*z);
            near(q[2],span*z);
            n++;
        });
    }
    assert.throws(()=>M.samples({...a,key:[0,0,245]},0,cut,p,o),/edge clearance/);
    assert.throws(()=>M.samples({...a,offset:6},0,cut,p,o),/shorter/);
    assert.throws(()=>M.samples({...b,key:b.key.slice(1)},cut,48,p,o),/landmark/);
    assert.throws(()=>M.path({...o,cut:0}),/Allow/);
    assert.throws(()=>M.path({...o,speed:[0,0,1000]}),/collapse/);
   }
  }
 }
 for(const count of [1,7,20,61]){
  const cols=Math.min(count,6),cards=M.grid(w,h,count,cols,30,8,1.2);
  for(const [x,y,cw,ch] of cards){
    near(cw/ch,1.2);
    assert(x-cw/2>=29.999&&y-ch/2>=29.999&&x+cw/2<=w-29.999&&y+ch/2<=h-29.999);
  }
  near(cards[count-1][0]+cards[count-(count%cols||cols)][0],w);
 }
}
assert.throws(()=>M.grid(200,100,3,4,0,4,1));
assert.throws(()=>M.grid(10,10,3,2,9,4,1));
assert.throws(()=>M.solveCamera(100,200,200,[0,0,0],123,[0,100,0]));
console.log("Verified "+n+" landmark and projection samples. Worst absolute error: "+worst+" px.");
vm.runInContext(read("Exposure.jsxinc"),ctx);
new vm.Script(read("Sunfold.jsx").replace(/^\s*#(?:include|target).*$/gm,""));
const E=ctx.Exposure;
let timings=0;
for(const rate of [24,24000/1001,25,30,60]){
    const c={frameDuration:1/rate,duration:288/rate,width:1920,height:1080,pixelAspect:1};
    const src={frameDuration:1/rate,duration:142/rate,hasVideo:true};
    for(const [start,release,stop,source] of [[127,142,262,0],[0,0,2,140],[0,1,3,86],[30,45,102,81]]){
        const {times,values,last}=E.timing(c,src,start,release,stop,source);
        assert.equal(times.length,start<release?3:2);
        near(last,source+stop-release-1);
        for(let at=start;at<stop;at++){
            let i=1;
            while(i<times.length-1 && times[i]*rate<at)i++;
            const part=(at/rate-times[i-1])/(times[i]-times[i-1]);
            near(rate*(values[i-1]+part*(values[i]-values[i-1])),source+Math.max(0,at-release));
            timings++;
        }
    }
    assert.throws(()=>E.timing(c,src,0,1,3,141),/Insufficient/);
    assert.throws(()=>E.timing(c,src,0,1,2,3),/at least/);
    assert.throws(()=>E.timing(c,src,0,1.5,4,3),/at least/);
    assert.throws(()=>E.timing(c,{...src,frameDuration:1/(rate+1)},0,1,3,4),/Conform/);
    assert.throws(()=>E.timing(c,{...src,mainSource:{isStill:true}},0,1,3,4),/timed/);
    assert.throws(()=>E.geometry(c,[[0,1,2,12,12,0],[0,1,2,8,8,0]]),/frame/);
    assert.throws(()=>E.geometry(c,[[0,1,2,12,12,0],[1,1,2,-8,8,0]]),/geometry/);
    for(const [x,y] of [[0,0],[960,540],[1533,445],[-133,2000]]){
        const diameter=E.cover(c,x,y,4);
        const g=E.geometry(c,[[127,x,y,0,0,-18],[150,x,y,diameter,diameter,0]]);
        near(g.times[1]*rate,150);near(g.positions[0][0],x);near(g.angles[0],-18);
        for(const X of [0,c.width]) for(const Y of [0,c.height]){
            assert(Math.hypot(X-x,Y-y)+4<=diameter/2+1e-8);
        }
    }
}
console.log("Verified "+timings+" time-remap samples and off-center aperture coverage.");
