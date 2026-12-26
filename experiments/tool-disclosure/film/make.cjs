'use strict'
const {createCanvas,loadImage,GlobalFonts}=require('@napi-rs/canvas'),fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process'),{once}=require('node:events');
process.chdir(__dirname)
// An optional local TTF keeps Chinese captions available on other platforms.
if(fs.existsSync('local.ttf')) GlobalFonts.registerFromPath(path.resolve('local.ttf'),'Microsoft YaHei')
const W=1080,H=1920,FPS=30,span=36,cv=createCanvas(W,H),c=cv.getContext('2d'),tau=2*Math.PI
const K='#241a39',P='#7042e3',C='#fff9ee',Y='#ffdf4e',G='#c1ef66',B='#a4eff9',V='#dcd0ff',R='#ff645e'
const clamp=(x)=>Math.max(0,Math.min(x,1))
const out=x=>1-(1-clamp(x))**3
const pop=t=>t<0?0:t>.56?1:1-Math.cos(14*t)*Math.exp(-9*t)
function scope(fn){c.save();fn();c.restore()}
function place(x,y,ang,fn){scope(()=>{c.translate(x,y);c.rotate(ang);fn()})}
function box(x,y,w,h,r,color,stroke=K,l=0,sh=0){
  const path=()=>{c.beginPath();c.roundRect(x,y,w,h,r)}
  if(sh)scope(()=>{c.translate(sh*.65,sh);path();c.fillStyle=stroke;c.fill()})
  path();c.fillStyle=color;c.fill()
  if(l){c.strokeStyle=stroke;c.lineWidth=l;c.stroke()}
}
function disk(x,y,r,fill,l=0,col=K){if(r<=0)return;c.beginPath();c.arc(x,y,r,0,tau);c.fillStyle=fill;c.fill();if(l){c.strokeStyle=col;c.lineWidth=l;c.stroke()}}
function stroke(x,y,b,d,col,l){c.beginPath();c.moveTo(x,y);c.lineTo(b,d);c.strokeStyle=col;c.lineWidth=l;c.lineCap='round';c.stroke()}
function label(s,x,y,size,col=K,max=935,family='Microsoft YaHei',weight=900,extra=0){
  c.font=weight+' '+size+'px "'+family+'", "Microsoft YaHei"'
  c.textAlign='center';c.textBaseline='middle';c.lineJoin='round'
  const raw=c.measureText(s).width
  if(raw>max){size=Math.floor(size*max/raw);c.font=weight+' '+size+'px "'+family+'", "Microsoft YaHei"'}
  if(extra){c.strokeStyle=col;c.lineWidth=extra;c.strokeText(s,x,y)}
  c.fillStyle=col;c.fillText(s,x,y)
}
function title(s,y,sz=124,col=K,max=945,x=540){label(s,x,y,sz,col,max,'Microsoft YaHei',900,sz*.03)}
function latin(s,x,y,sz,col=K,max=900){label(s,x,y,sz,col,max,'Arial',900)}
function star(x,y,r,col=Y,a=0,edge=K,l=5,n=4){
 if(r<=0)return
 place(x,y,a,()=>{c.beginPath();for(let i=0;i<2*n;i++){const v=i*Math.PI/n,q=i%2?r*.30:r;c.lineTo(Math.sin(v)*q,Math.cos(v)*q)}c.closePath()
 c.fillStyle=col;c.fill();if(l){c.lineWidth=l;c.lineJoin='round';c.strokeStyle=edge;c.stroke()}})
}
const sheets={}
function bg(fill,t,mode=0,horiz=990){
 const key=fill+mode+horiz
 if(!sheets[key]){
 const temp=createCanvas(W,H),b=temp.getContext('2d')
 b.fillStyle=fill;b.fillRect(0,0,W,H)
 if(mode===1){
  b.save();b.translate(540,horiz)
  for(let i=0;i<28;i++){b.rotate(tau/28);b.fillStyle='#ffffff50';b.beginPath();b.moveTo(0,0);b.lineTo(-65,1750);b.lineTo(128,1750);b.fill()}
  b.restore()
 }
 if(mode===2){
   b.strokeStyle='#33204d12';b.lineWidth=2
   for(let i=-200;i<2100;i+=64){b.beginPath();b.moveTo(0,i);b.lineTo(W,i);b.stroke();b.beginPath();b.moveTo(i,0);b.lineTo(i,H);b.stroke()}
 }
 for(let x=0;x<=W;x+=24)for(let y=0;y<=H;y+=24){
  let radius=Math.max(.4,5-4.7*Math.sin(Math.PI*y/H));b.fillStyle=fill===K?'#eee4ff22':'#27104324';b.beginPath();b.arc(x+((y/24)%2)*12,y,radius,0,tau);b.fill()
 }
 sheets[key]=temp
 }
 c.drawImage(sheets[key],0,0)
}
function imprint(no,neg=false){
 const a=neg?C:K
 star(90,117,23,Y,-.2,a,4);latin('ASTRA',218,117,45,a)
 stroke(324,117,816,117,a,3)
 latin('0'+no+' / 08',918,117,34,a)
}
const images={}
function sprite(name,x,y,w,a=0){
 if(w<1)return
 const m=images[name];if(!m)throw Error(name)
 const [art,sx,sy,sw,sh]=m
 place(x,y,a,()=>{c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';c.drawImage(art,sx,sy,sw,sh,-w/2,-w*sh/sw/2,w,w*sh/sw)})
}
function cap(s,y=1510,w=830,fill=K,txt=C,sz=60,angle=-.026){
 place(540,y,angle,()=>{box(-w/2,-65,w,130,29,fill,K,5,fill===K?0:11);title(s,0,sz,txt,w-52,0)})
}
function confetti(t){
 for(let i=0;i<58;i++){
  const x=((i*571.4+t*11)%1170)-45+30*Math.sin(i+.8*t),y=((i*191+t*(130+i%6*45))%2180)-110
  const opacity=Math.max(clamp((Math.abs(x-540)-405)/91),clamp((y-386)/106)*clamp((1570-y)/115),clamp((y-1752)/130),clamp((68-y)/56))
  if(opacity>.01)place(x,y,i+t*(1.3+i%5),()=>{c.globalAlpha=opacity;box(-9,-21,18,42,2,[Y,P,G,R,C][i%5],K,3)})
 }
}

const stops=[0,4,8,13,17,22,27,32,36]
function tag(s,y,w=620,txt=K,fill=C,size=46){
 box((1080-w)/2,y-47,w,94,47,fill,K,5);title(s,y,size,txt,w-42)
}
function head(s,y=290,z=102){title(s,y,z,K,922)}
function badge(x,y,str,col,w=360,ang=0){
 place(x,y,ang,()=>{box(-w/2,-59,w,118,25,col,K,6,10);title(str,0,57,K,w-32,0)})
}
function mark(x,y,s,scale=1){
 place(x,y,-.13,()=>{c.scale(scale,scale);disk(0,0,56,G,7);stroke(-25,-2,-6,21,K,13);stroke(-6,21,28,-20,K,13)})
}
function bars(y,name,val,ratio,fill,t,w=872){
 const p=out(t/.75)
 title(name,y,61,K,440,300)
 latin(val,810,y,70,K,310)
 box(104,y+70,w,94,26,C,K,6,8)
 if(p>.01)box(104,y+70,Math.max(15,w*ratio*p),94,26,fill,K,6)
}
function files(y,t,mode){
 const cols=['场记','剪辑','场次','道具']
 for(let i=0;i<4;i++){
  let x=199+227*i, on=mode===0||i===0,d=out((t-i*.08)/.42)
  const f=mode===1&&i===0?Math.sin(clamp(t/1.8)*Math.PI):0
  place(x,y+(1-d)*90-f*16,0,()=>{
   c.globalAlpha=d
   box(-99,-103,112,68,15,on?(mode===1?G:B):V,K,5)
   box(-99,-78,198,194,20,on?(mode===1?G:B):C,K,5,8)
   title(cols[i],-34,42,K,160,0)
   if(on) {
    for(let j=0;j<6;j++){
     let a=out((t-.2-i*.05-j*.052)/.28)
     if(a>0)box(-73+51*(j%3),9+43*Math.floor(j/3),42,34*a,7,C,K,4)
    }
   } else{stroke(-32,50,32,50,K,7);stroke(0,18,0,82,K,7)}
  })
 }
}
// The highlighted part of the bar represents tokens saved over both rounds.
function saved(y,ratio,t) {
 const v=out((t-.93)/.35),x=104+872*ratio,w=872*(1-ratio)
 if(v<=0)return
 scope(()=>{c.globalAlpha=v
   box(x,y,w,94,24,Y,K,6)
   title('省下 47.84%',y+47,57,K,w-35,x+w/2)
 })
}
function burst(x,y,t){
 if(t<0||t>1.2)return
 const v=clamp(t/1.2)
 for(let i=0;i<19;i++){
   const ang=tau*i/19,r=(i%2?245:318)*out(v)
   star(x+r*Math.cos(ang),y+r*.7*Math.sin(ang)+v*v*58,32*Math.sin(Math.PI*v),i%2?Y:C,ang+v*3,K,4)
 }
}
function hero(t){
 const beat=Math.cos(7*t)
 head('Token 省了',307,133)
 place(540,589,-.04,()=>{
  const z=.943+.057*pop(t+.03)
  c.scale(z,z)
  box(-455,-158,910,316,46,K,K,8,12)
  latin('47.84%',0,0,249,Y,838)
 })
 const joy=(s)=>Math.max(0,Math.sin(s*3.8))**2
 const leap=joy(t),jump=joy(t-.22)
 burst(375,1073,t-.04);burst(785,1130,t-.33)
 sprite('green',805,1145-65*jump,438,.076+.046*beat)
 sprite('05',374,1116-70*leap,638,-.085+.039*beat)
 star(135,817,47,C,t/2);star(942,883,54,G,-t*.8)
 star(701,1357,42,Y,.7*t)
 place(540,1510,.023,()=>{
  box(-428,-81,856,162,30,C,K,7,11)
  title('两边都是',-1,76,K,353,-205)
  latin('10/10',138,0,103,P,300)
  mark(354,-4,'',.69+.08*Math.sin(4*t))
 })
 title('24 个工具  ·  5 道合成题 × 2 轮',1692,51)
}
function frame(t){
 const i=Math.min(7,stops.findIndex(s=>s>t)-1),a=t-stops[i]
 const b=Math.sin(t*3), lift=i===0?0:(1-out(a/.32))*85
 c.clearRect(0,0,W,H)
 bg([Y,V,B,G,V,C,Y,G][i],t,[1,2,2,1,2,2,2,1][i],920)
 if(i===0||i===3||i===7)confetti(t)
 imprint(i+1)
 scope(()=>{c.translate(0,lift)
 if(i===0){
   hero(t)
 }else if(i===1){
   head('同样 24 个工具',310)
   tag('什么时候给工具说明？',482,685)
   badge(284,650,'全部常驻',B,374,-.03)
   title('一开始就给 24 份',645,50,K,456,727)
   files(891,a,0)
   badge(284,1161,'按组加载',G,374,.02)
   title('查场记，只给这 6 份',1160,49,K,492,728)
   files(1398,a-.5,1)
   title('相同的模型、题目和读取权限',1662,52)
 }else if(i===2){
   head('场记 SL-42',293,108);head('同步标识是什么？',448,84)
   const steps=[['01','找组','展开「场记」',V],['02','查询','slate_sync',Y],['03','回传','海盐7264',G]]
   for(let k=0;k<3;k++){
    let r=out((a-.18-k*1.00)/.42)
    if(r<=0)continue
    place(543+(1-r)*300,692+k*210,0,()=>{
     c.globalAlpha=r;box(-446,-80,884,161,27,C,K,6,10)
     disk(-355,0,49,steps[k][3],4);latin(steps[k][0],-355,0,41)
     title(steps[k][1],0,55,K,200,-190)
     title(steps[k][2],0,67,k===2?P:K,455,162)
    })
   }
   sprite('code',286,1450+9*b,417,.025*b)
   title('让模型自己找',1407,63,K,480,738)
   title('不告诉它答案',1511,56,P,460,738)
   if(a>3)mark(910,1201,1,pop(a-3)*1.12)
   tag('按需组 · 合成场记实测',1707,674,K,C,43)
 }else if(i===3){
   head('5 道题，做两轮',315,100)
   tag('第二轮交换先后顺序',481,719)
   for(let k=0;k<2;k++){
    let x=307+k*460
    box(x-204,700,408,490,39,k?G:B,K,8,13)
    title(k?'按需':'常驻',799,72,K,355,x)
    latin('10 / 10',x,977,109,K,373)
    mark(x,1151,k,pop(a-.18-.24*k))
   }
   sprite('05',258,1475+10*b,371,-.05);sprite('green',807,1472-10*b,372,.07)
   cap('一个都没答错！',1678,739,K,C,67,-.02)
 }else if(i===4){
   head('到底省了多少？',303,101)
   tag('全程 token 数  ·  每组 10 次',476,807)
   bars(663,'全部常驻','56,110',1,B,a)
   bars(945,'按需加载','29,266',29266/56110,G,a-.22)
   saved(1015,29266/56110,a)
   const v=out((a-1.08)/.88),n=Math.round(26844*v).toLocaleString('en-US')
   burst(542,1385,a-1.85)
   place(540,1394,-.031,()=>{
     box(-439,-160,878,320,35,K,K,6,10)
     title('省下',-4,72,C,162,-337)
     latin(n,2,0,152,Y,432)
     latin('tokens',329,15,56,C,169)
   })

   title('找工具、调用、回传，全算上了',1673,51)
 }else if(i===5){
   head('查几组，能省多少？',308,100)
   tag('全程 token 节省比例',479,606)
   const lines=[['不用查','81.05%',.8105,G,'改句、拒绝越权请求'],['查一组','49.56%',.4956,B,'查场记、查指定剪辑版本'],['查两组','24.02%',.2402,Y,'先查道具编号，再查刻字']]
   for(let k=0;k<3;k++){
     let y=654+k*325,r=lines[k];title(r[0],y,62,K,300,244)
     latin(r[1],796,y,81,P,330)
     box(112,y+65,858,75,22,C,K,6,7)
     let v=out((a-.08-k*.33)/.7)
     if(v>.01)box(112,y+65,Math.max(16,858*v*r[2]),75,22,r[3],K,6)
     title(r[4],y+210,43,K,822)
   }
   cap('去掉不用查的题呢？',1671,891,K,C,54,-.019)
 }else if(i===6){
   head('只算要查资料的题',294,97)
   tag('3 道题 × 2 轮  ·  两边都全对',462,816)
   place(540,754,-.024,()=>{
     box(-438,-163,876,326,31,C,K,7,10)
     title('全部常驻',-88,52,K,298,-222);title('按需加载',-88,52,K,298,220)
     latin('43,786',-222,25,107,K,346);latin('26,930',220,25,107,P,348)
     stroke(-29,25,30,25,K,10);stroke(10,5,30,25,K,10);stroke(10,45,30,25,K,10)
     latin('TOKENS',0,119,32,K)
   })
   sprite('04',213,1255+7*b,339,-.06)
   place(673,1235,-.055,()=>{
    let z=.92+.08*pop(a-.48);c.scale(z,z)
    box(-299,-185,598,370,40,K)
    title('还省了',-90,68,C,431,0)
    latin('38.50%',0,55,153,G,551)
   })
   star(887,993,40,C,-t);star(474,1457,49,V,t)
   cap('真用上工具，也省了近四成！',1655,918,C,K,57,.015)
 }else{
   head('工具一个没少',294,113)
   cap('Token 省了近一半！',534,910,K,Y,91,-.022)
   sprite('03',408,1021+11*b,624*(.94+.06*pop(a)),-.075)
   sprite('green2',784,1112-b*10,436,.10)
   star(852,751,63,Y,a);star(138,1258,48,C,-a)
   tag('每题平均多等 1.35 秒',1450,751,K,C,55)
   title('GPT-6.3-Astra · 自建框架 · 5 道合成题',1603,43)
   title('用量降幅不能直接折算成订阅费',1682,43)
 }
 })
 for(let k=0;k<8;k++){
  let x=104+k*110,y=1811
  box(x,y,97,11,5,'#241a3933');let u=clamp((t-stops[k])/(stops[k+1]-stops[k]))
  if(u>0)box(x,y,Math.max(6,97*u),11,5,P)
 }
}
async function main(){
 const art=await loadImage('cast.png')
 for(const [i,n] of ['green','green2','code','shock'].entries()){
  const y=i>=2?585:0,h=i>=2?art.height-585:585
  images[n]=[art,(i%2)*627,y,627,h]
 }
 for(const n of ['01','03','04','05']){let img=await loadImage(n+'.png');images[n]=[img,0,0,img.width,img.height]}
 const sheet=createCanvas(1200,1068),ss=sheet.getContext('2d')
 for(const [n,t] of [2.6,6.6,11.65,15.1,19.6,24.8,30.1,34.4].entries()){
  frame(t);ss.drawImage(cv,n%4*300,Math.floor(n/4)*534,300,534)
  if(n===0)fs.writeFileSync('cover.png',cv.toBuffer('image/png'))
 }
 fs.writeFileSync('check.png',sheet.toBuffer('image/png'))
 if(!process.argv.includes('--render'))return
 const ff=spawn('ffmpeg',['-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1080x1920','-r','30','-i','pipe:0','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','5','-preset','fast','-crf','17','-profile:v','high','-an','-map_metadata','-1','-movflags','+faststart','picture.mp4'],{windowsHide:true,stdio:['pipe','ignore','inherit']})
 const done=once(ff,'close')
 for(let i=0;i<FPS*span;i++){frame(i/FPS);if(!ff.stdin.write(Buffer.from(cv.data())))await once(ff.stdin,'drain');if(i%270===0)console.log(i)}
 ff.stdin.end();if((await done)[0])process.exitCode=1
}
main().catch(e=>{console.error(e);process.exitCode=1})
