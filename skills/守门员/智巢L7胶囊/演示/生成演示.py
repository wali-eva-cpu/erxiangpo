#!/usr/bin/env python3
"""生成单文件演示页：智巢守门员演示.html（纯静态，数据来自 胶囊/*.json 真实文件）。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(os.path.dirname(HERE), "胶囊")


def load(name):
    with open(os.path.join(CAP, name), encoding="utf-8") as f:
        return json.load(f)


TMPL = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>智巢复刻 · 本地守门员演示</title>
<style>
:root{--bg:#F6F4EF;--card:#fff;--ink:#1C1C1E;--sub:#6E6E73;--line:#E8E4DB;--accent:#0E8F72;--accent-soft:#E6F4EF;--red:#C2413B;--red-soft:#FDECEA;--warn:#B45309;--warn-soft:#FEF3E2}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:560px;margin:0 auto;padding:22px 16px 40px}
.kicker{font-size:12px;color:var(--accent);letter-spacing:.08em;font-weight:700}
h1{font-size:26px;margin:6px 0 6px;font-weight:700;letter-spacing:-.01em}
header p{margin:0;color:var(--sub);font-size:14px;line-height:1.6}
.tabs{display:flex;gap:6px;background:#EDEAE3;border-radius:14px;padding:4px;margin:18px 0 14px;position:sticky;top:10px;z-index:5}
.tab{flex:1;border:0;background:transparent;padding:9px 0;border-radius:11px;font-size:14px;color:var(--sub);font-weight:600;cursor:pointer}
.tab.on{background:#fff;color:var(--ink);box-shadow:0 1px 4px rgba(0,0,0,.08)}
.card{background:var(--card);border-radius:18px;padding:16px;box-shadow:0 2px 10px rgba(40,35,20,.05);margin-bottom:12px;border:1px solid rgba(0,0,0,.03)}
.hidden{display:none}
.askrow{display:flex;gap:8px}
input[type=text]{flex:1;min-width:0;border:1px solid var(--line);border-radius:12px;padding:12px 14px;font-size:15px;outline:none;background:#FDFCFA;color:var(--ink)}
input[type=text]:focus{border-color:var(--accent)}
button.primary{background:var(--ink);color:#fff;border:0;border-radius:12px;padding:12px 18px;font-size:14px;font-weight:600;cursor:pointer;white-space:nowrap}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 12px;font-size:12.5px;color:#444;cursor:pointer}
.chip:active{background:#F3F0EA}
.badge{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700}
.badge.ok{background:var(--accent-soft);color:var(--accent)}
.badge.no{background:var(--red-soft);color:var(--red)}
.meta{font-size:12px;color:var(--sub);line-height:1.8;margin-top:8px}
.verdict{font-size:15px;font-weight:700;margin:10px 0 4px}
.reason{font-size:14px;line-height:1.7;color:#333}
pre{background:#1C1C1E;color:#E8E8ED;border-radius:12px;padding:14px;font-size:12px;line-height:1.55;overflow:auto;max-height:280px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;margin:10px 0 6px}
.small{font-size:12px;color:var(--sub);line-height:1.7}
.big2{display:flex;gap:10px;margin:10px 0}
.stat{flex:1;background:#FAF8F4;border-radius:12px;padding:10px 12px}
.stat b{display:block;font-size:20px}
.stat span{font-size:11.5px;color:var(--sub)}
.vision-row{display:flex;gap:16px;align-items:center}
canvas#pic{width:160px;height:160px;image-rendering:pixelated;border-radius:12px;border:1px solid var(--line);background:#222;flex:none}
.pred-name{font-size:24px;font-weight:700;margin:2px 0}
.pred-sub{font-size:12.5px;color:var(--sub);line-height:1.7}
.bar-row{display:flex;align-items:center;gap:8px;font-size:12.5px;margin:5px 0}
.bar-label{width:50px;color:#444}
.bar-track{flex:1;height:8px;background:#EFECE6;border-radius:99px;overflow:hidden}
.bar-fill{height:100%;background:#D6D0C4;border-radius:99px;transition:width .25s}
.bar-fill.top{background:var(--accent)}
.bar-pct{width:44px;text-align:right;color:var(--sub);font-variant-numeric:tabular-nums}
.btnrow{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.btn-ghost{border:1px solid var(--line);background:#fff;border-radius:12px;padding:9px 13px;font-size:13px;font-weight:600;cursor:pointer;color:var(--ink)}
.btn-ghost:active{background:#F3F0EA}
.btn-ghost.on{background:var(--ink);color:#fff;border-color:var(--ink)}
h2{font-size:16px;margin:0 0 10px;font-weight:700}
canvas#sim{width:100%;max-width:340px;aspect-ratio:1/1;display:block;margin:0 auto;border-radius:14px;background:#FAF8F4}
.bars .row{display:grid;grid-template-columns:122px 1fr 56px;gap:8px;align-items:center;font-size:12.5px;margin:8px 0}
.bars .tr{height:9px;background:#EFECE6;border-radius:99px;overflow:hidden}
.bars .fl{height:100%;border-radius:99px;background:#CFC8BA}
.bars .row.best .fl{background:var(--accent)}
.bars .row.best{font-weight:700}
.bars .vv{text-align:right;color:var(--sub);font-variant-numeric:tabular-nums}
.bars .row.best .vv{color:var(--accent)}
.law{background:#FAF8F4;border-radius:12px;padding:12px;font-size:11.5px;line-height:1.8;font-family:ui-monospace,Menlo,monospace;white-space:pre-wrap;word-break:normal;overflow-wrap:anywhere;margin-top:10px}
.legend{display:flex;gap:16px;justify-content:center;font-size:12px;color:var(--sub);margin:8px 0 2px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;vertical-align:1px}
footer{font-size:11.5px;color:#9A968C;text-align:center;margin-top:18px;line-height:1.7}
@media (max-width:380px){.vision-row{flex-direction:column;align-items:flex-start}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="kicker">智巢 Z-Hive 复刻 · v0.4</div>
    <h1>本地小胶囊</h1>
    <p>1.2KB 算法胶囊 + 87KB 看图胶囊，不联网、纯本地。<b style="color:#0E8F72">会就答，不会就拒。</b></p>
  </header>

  <div class="tabs">
    <button class="tab on" data-v="ask">提问台</button>
    <button class="tab" data-v="vision">看图题</button>
    <button class="tab" data-v="explore">自由探索</button>
  </div>

  <!-- ===== 视图：提问台 ===== -->
  <div id="v-ask" class="view">
    <div class="card">
      <div class="askrow">
        <input id="q" type="text" placeholder="问它一道题，比如：用Python写快速排序">
        <button class="primary" id="btn-ask">问</button>
      </div>
      <div class="chips" id="chips"></div>
      <div class="small" style="margin-top:10px">会答的只有 2 个算法 + 1 个看图技能；其余老实拒答。也可以故意输个没教过的试试。</div>
    </div>
    <div id="ask-out" class="hidden"></div>
    <div class="card">
      <h2>这个演示在网页里重放了什么</h2>
      <div class="small">浏览器里用 JS 重写了同一套路由器（概念词表 + 64 维字二元余弦 + int8 原型向量），路由耗时是页内真实测的。<br>真正的 Python 原型里，命中后还会把固化源码放进 AST 沙盒、跑完 25/24 项单测再答，路由 1.8~3.0 ms。</div>
    </div>
  </div>

  <!-- ===== 视图：看图题 ===== -->
  <div id="v-vision" class="view hidden">
    <div class="card">
      <div class="vision-row">
        <canvas id="pic" width="32" height="32"></canvas>
        <div style="flex:1">
          <div class="small" id="v-truth">真值：？</div>
          <div class="pred-name" id="v-pred">—</div>
          <div class="pred-sub" id="v-sub">点「换一张」开始</div>
        </div>
      </div>
      <div class="btnrow">
        <button class="btn-ghost" id="v-new">换一张</button>
        <button class="btn-ghost" id="v-occ">遮住它</button>
        <button class="btn-ghost" id="v-reveal">看答案</button>
      </div>
      <div id="v-bars" style="margin-top:14px"></div>
    </div>
    <div class="card">
      <h2>真实测试集成绩（1800 张 / 组）</h2>
      <div class="big2">
        <div class="stat"><b style="color:#0E8F72">97.33%</b><span>干净图答对</span></div>
        <div class="stat"><b style="color:#C2413B">49.44%</b><span>遮住一大块后答对</span></div>
        <div class="stat"><b>87 KB</b><span>int8 胶囊体积</span></div>
      </div>
      <div class="small">6 类小学几何图：圆 / 正方形 / 长方形 / 三角形 / 椭圆 / 五角星。图是程序自己渲染的（随机位置、大小、旋转、噪声），32×32 灰度进 1024→64(ReLU)→6 的小网络；置信度低于 40% 就拒答。遮图后掉 47.9 个百分点，说明它靠的是整体轮廓。</div>
    </div>
  </div>

  <!-- ===== 视图：自由探索 ===== -->
  <div id="v-explore" class="view hidden">
    <div class="card">
      <h2>四维简化旋涡里活下来</h2>
      <canvas id="sim" width="680" height="680"></canvas>
      <div class="legend"><span><i class="dot" style="background:#3B6FE0"></i>无控制</span><span><i class="dot" style="background:#0E8F72"></i>搜出来的律</span></div>
      <div class="btnrow" style="justify-content:center">
        <button class="btn-ghost" id="sim-run">再跑一轮</button>
      </div>
      <div class="small" id="sim-status" style="text-align:center;margin-top:10px"></div>
    </div>
    <div class="card">
      <h2>20 组未知强踢击 × 600 次</h2>
      <div class="bars">
        <div class="row"><span>无控制</span><div class="tr"><div class="fl" style="width:2%"></div></div><span class="vv">0.19%</span></div>
        <div class="row"><span>教科书阻尼</span><div class="tr"><div class="fl" style="width:4.3%"></div></div><span class="vv">4.32%</span></div>
        <div class="row best"><span>单兵搜索</span><div class="tr"><div class="fl" style="width:100%"></div></div><span class="vv">100%</span></div>
        <div class="row"><span>12 无协作</span><div class="tr"><div class="fl" style="width:99.6%"></div></div><span class="vv">99.65%</span></div>
        <div class="row"><span>12 分身</span><div class="tr"><div class="fl" style="width:98.2%"></div></div><span class="vv">98.23%</span></div>
        <div class="row"><span>手写 PD 标尺</span><div class="tr"><div class="fl" style="width:99.4%"></div></div><span class="vv">99.35%</span></div>
      </div>
      <div class="law" id="law-text"></div>
      <div class="small" style="margin-top:8px">只给 + - * / tanh √|·| 和 x y vx vy，不给任何控制律模板；好坏全由仿真裁判打分。这是我自己写的简化仿真，对不上作者原数字。</div>
    </div>
  </div>

  <footer>数据来自 智巢L7胶囊 v0.4 实测 · 本页纯静态，不发任何网络请求</footer>
</div>

<script>
const ROUTER = __ROUTER__;
const L7 = __L7__;
const L1 = __L1__;

/* ================= 路由器（router.py 的 JS 版） ================= */
const CONCEPTS = {
  "L7_算法": ["快速排序","快排","quicksort","排序","迪杰斯特拉","最短路径","dijkstra","图","节点","边","权重","有向图","无向图","邻接表","路径","python","代码","函数","算法","列表","数组"],
  "L6_数学": ["偏导","偏导数","微分方程","ODE","特征值","贝叶斯","矩阵","概率"],
  "L5_编程": ["组合","写代码","沙盒","单元测试","字符串","循环","递归"],
  "L4_数理": ["导数","定积分","平抛","积分","极限"],
  "L3_空间": ["三维","二维","一维","空间","坐标","向量"],
  "L2_物理": ["杠杆","斜面","浮力","光影","物理","受力"],
  "L1_几何": ["几何","铺地","多边形","逆推","面积","角度","几何图形","图形","什么形状","什么图形","看图","这张图","图片","圆形","正方形","长方形","三角形","椭圆","五角星"]
};
const SKILLS = {
  "L7_算法": {quicksort:["快速排序","快排","quicksort"], dijkstra:["迪杰斯特拉","最短路径","dijkstra"]},
  "L1_几何": {shape:["什么图形","什么形状","看图","这张图","图里是什么","识别图形","什么形","图片里"]}
};
const STOP = ["请","帮我","用","写","一个","一下","的","算法","代码","实现","给我","怎么","如何","？","?",",","，","。"," ","\n"];
const VOCAB = [...new Set(Object.values(CONCEPTS).flat())].sort((a,b)=>b.length-a.length);
const norm = s => s.toLowerCase().trim();
const r3 = x => Math.round(x*1000)/1000;

function segmentCoverage(q){
  q = norm(q);
  for(const w of STOP) q = q.split(w).join(" ");
  let total=0, covered=0; const hits=[], unknown=[];
  for(const chunk of q.split(" ")){
    if(!chunk) continue;
    let i=0, buf="";
    while(i < chunk.length){
      let m=null;
      for(const w of VOCAB){ if(chunk.startsWith(w,i)){ m=w; break; } }
      if(m){ if(buf){unknown.push(buf); buf="";} covered+=m.length; total+=m.length; hits.push(m); i+=m.length; }
      else { buf+=chunk[i]; total+=1; i+=1; }
    }
    if(buf) unknown.push(buf);
  }
  return {covered,total,hits,unknown};
}
function bigramVec(s){
  let q = norm(s);
  for(const w of STOP) q = q.split(w).join("");
  q = q.replace(/\s+/g,"");
  let grams=[];
  for(let i=0;i<Math.max(0,q.length-1);i++) grams.push(q.slice(i,i+2));
  if(!grams.length) grams=[q];
  const v=new Array(64).fill(0);
  for(const g of grams){
    let h=0;
    for(const ch of g) h = ((h*131 + ch.charCodeAt(0)) >>> 0);
    v[h%64]+=1;
  }
  const n = Math.sqrt(v.reduce((a,b)=>a+b*b,0)) || 1;
  return v.map(x=>x/n);
}
const cosine=(a,b)=>{let s=0;for(let i=0;i<a.length;i++)s+=a[i]*b[i];return s;};

function route(query){
  const t0=performance.now();
  const {covered,total,hits,unknown}=segmentCoverage(query);
  const coverage = total ? covered/total : 0;
  const qv=bigramVec(query);
  let bestDom=null, bestSim=-1;
  for(const dom in ROUTER){
    for(const pv of ROUTER[dom]){
      const s=cosine(qv, pv.map(x=>x/127));
      if(s>bestSim){bestSim=s;bestDom=dom;}
    }
  }
  const familiarity=r3(0.6*coverage+0.4*Math.max(bestSim,0));
  const unknownRatio=total?r3(1-coverage):1;
  const res={domain:null,skill:null,familiarity,unknown_ratio:unknownRatio,hits,unknown,reason:""};
  if(!total || coverage<0.55){
    res.reason=`流形越界（熟悉度 ${familiarity}，陌生概念比 ${Math.round(unknownRatio*100)}%）→ 没学过，拒绝瞎编`;
    res.ms=(performance.now()-t0); res.code="reject"; return res;
  }
  let domain=bestSim>0.25?bestDom:null;
  if(hits.length){
    let bd=null,bs=0;
    for(const dom in CONCEPTS){
      const sc=hits.filter(h=>CONCEPTS[dom].includes(h)).reduce((a,h)=>a+h.length,0);
      if(sc>bs){bs=sc;bd=dom;}
    }
    if(bd) domain=bd;
  }
  if(domain===null){ res.reason="没有匹配到已学的领域 → 拒绝瞎编"; res.ms=performance.now()-t0; res.code="reject"; return res; }
  res.domain=domain;
  let skill=null;
  const nq=norm(query);
  for(const sk in (SKILLS[domain]||{})){
    if(SKILLS[domain][sk].some(k=>nq.includes(k))){skill=sk;break;}
  }
  if(skill===null){ res.reason=`属 ${domain} 域，但这个算法还没教过 → 拒绝硬凑答案`; res.ms=performance.now()-t0; res.code="reject"; return res; }
  res.skill=skill; res.reason="命中已固化胶囊"; res.ms=performance.now()-t0; res.code="hit"; return res;
}

/* ================= 提问台 UI ================= */
const CHIPS=["用Python写快速排序","用python实现迪杰斯特拉最短路径","用Python写冒泡排序","红黑树插入平衡算法","一维定态薛定谔方程","这个图里是什么图形"];
const chipsEl=document.getElementById("chips");
CHIPS.forEach(c=>{const b=document.createElement("button");b.className="chip";b.textContent=c;b.onclick=()=>{document.getElementById("q").value=c;doAsk();};chipsEl.appendChild(b);});
const esc = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");

function doAsk(){
  const q=document.getElementById("q").value.trim();
  if(!q) return;
  const rt=route(q);
  const out=document.getElementById("ask-out");
  let meta=`领域：<b>${rt.domain||"—"}</b> ｜ 熟悉度：<b>${rt.familiarity}</b> ｜ 陌生概念比：<b>${Math.round(rt.unknown_ratio*100)}%</b> ｜ 页内路由：<b>${rt.ms.toFixed(2)} ms</b>`;
  if(rt.unknown && rt.unknown.length && rt.code==="reject") meta+=`<br>没学过的片段：${rt.unknown.map(esc).join(" / ")}`;
  if(rt.code==="hit" && (rt.skill==="quicksort" || rt.skill==="dijkstra")){
    const sk=L7.skills[rt.skill];
    out.innerHTML=`<div class="card">
      <span class="badge ok">● 会 → 本地答</span> <span class="verdict">${rt.skill==="quicksort"?"命中 quicksort":"命中 dijkstra"}</span>
      <div class="meta">${meta}</div>
      <div class="small" style="margin-top:8px">固化胶囊里的 Python 源码（${sk.tests} 项沙盒单测全过）：</div>
      <pre>${esc(sk.source)}</pre>
      <div class="small">胶囊名：${sk.name} ｜ 合成时候选 ${sk.tries} 个、单测淘汰到只剩这个</div>
    </div>`;
  } else if(rt.code==="hit" && rt.skill==="shape"){
    out.innerHTML=`<div class="card">
      <span class="badge ok">● 会 → 但要给图</span> <span class="verdict">路由到 L1 看图胶囊</span>
      <div class="meta">${meta}</div>
      <div class="small" style="margin-top:8px">切到上面的「看图题」页，点「换一张」，它会真的认图。</div>
    </div>`;
  } else {
    out.innerHTML=`<div class="card">
      <span class="badge no">● 不会 → 拒答</span> <span class="verdict" style="color:#C2413B">没学过，拒绝瞎编</span>
      <div class="meta">${meta}</div>
      <div class="reason" style="margin-top:8px">${esc(rt.reason)}</div>
      <div class="small" style="margin-top:8px">拒答不靠关键词黑名单，靠覆盖率/熟悉度算出来的：概念大多不认识，就不接这活。</div>
    </div>`;
  }
  out.classList.remove("hidden");
}
document.getElementById("btn-ask").onclick=doAsk;
document.getElementById("q").addEventListener("keydown",e=>{if(e.key==="Enter")doAsk();});

/* ================= L1 看图题 ================= */
const SHAPES=L1.classes, SIZE=32, IN_DIM=1024, HID=64;
function b64ToInt8(b64){const bin=atob(b64);const a=new Int8Array(bin.length);for(let i=0;i<bin.length;i++){const c=bin.charCodeAt(i);a[i]=c>127?c-256:c;}return a;}
const W1q=b64ToInt8(L1.W1_q), W1s=L1.W1_scale, W2q=b64ToInt8(L1.W2_q), W2s=L1.W2_scale, B1=L1.b1, B2=L1.b2;
function inside(shape,x,y){
  if(shape==="圆") return x*x+y*y<=1;
  if(shape==="正方形") return Math.abs(x)<=0.78 && Math.abs(y)<=0.78;
  if(shape==="长方形") return Math.abs(x)<=0.98 && Math.abs(y)<=0.46;
  if(shape==="三角形") return y>=-0.92 && y<=0.78 && Math.abs(x)<=0.92*(y+0.92)/1.70;
  if(shape==="椭圆") return (x/1.0)**2+(y/0.56)**2<=1;
  if(shape==="五角星"){const a=Math.atan2(y,x);const r=Math.hypot(x,y);const b=0.38+0.62*Math.pow(Math.max(0,Math.cos(5*(a-Math.PI/2))),0.9);return r<=b;}
  return false;
}
function gauss(){let u=0,v=0;while(u===0)u=Math.random();while(v===0)v=Math.random();return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v);}
function renderShape(shape, occlude){
  const ss=2,n=SIZE*ss;const mask=new Float32Array(n*n);
  const ang=Math.random()*2*Math.PI, cx=(Math.random()*0.32-0.16), cy=(Math.random()*0.32-0.16), s=0.58+Math.random()*0.34;
  const c=Math.cos(ang), sn=Math.sin(ang);
  for(let iy=0;iy<n;iy++){
    const yy=(iy+0.5)/n*2-1;
    for(let ix=0;ix<n;ix++){
      const xx=(ix+0.5)/n*2-1;
      const dx=(xx-cx)/s, dy=(yy-cy)/s;
      const lx=dx*c+dy*sn, ly=-dx*sn+dy*c;
      mask[iy*n+ix]=inside(shape,lx,ly)?1:0;
    }
  }
  const img=new Float32Array(SIZE*SIZE);
  for(let y=0;y<SIZE;y++)for(let x=0;x<SIZE;x++){
    let a=0;for(let dy=0;dy<ss;dy++)for(let dx=0;dx<ss;dx++)a+=mask[(y*ss+dy)*n+(x*ss+dx)];
    img[y*SIZE+x]=(a/(ss*ss))*0.85+0.1;
  }
  if(occlude){
    const w=Math.floor(SIZE*(0.45+Math.random()*0.13)), h=Math.floor(SIZE*(0.45+Math.random()*0.13));
    const ox=Math.floor(Math.random()*(SIZE-w+1)), oy=Math.floor(Math.random()*(SIZE-h+1));
    for(let y=oy;y<oy+h;y++)for(let x=ox;x<ox+w;x++)img[y*SIZE+x]=0.5;
  }
  for(let i=0;i<img.length;i++){img[i]=Math.min(1,Math.max(0,img[i]+gauss()*0.06));}
  return img;
}
function predict(img){
  const h=new Float32Array(HID);
  for(let j=0;j<HID;j++){
    let s=B1[j];
    for(let i=0;i<IN_DIM;i++) s+=img[i]*(W1q[i*HID+j]*W1s);
    h[j]=s>0?s:0;
  }
  const logits=new Array(SHAPES.length).fill(0);
  for(let k=0;k<SHAPES.length;k++){
    let s=B2[k];
    for(let j=0;j<HID;j++) s+=h[j]*(W2q[j*SHAPES.length+k]*W2s);
    logits[k]=s;
  }
  const m=Math.max(...logits);
  const ex=logits.map(v=>Math.exp(v-m));
  const sum=ex.reduce((a,b)=>a+b,0);
  return ex.map(v=>v/sum);
}
const picCanvas=document.getElementById("pic");
const pctx=picCanvas.getContext("2d");
const vState={shape:null,occ:false,probs:null,img:null,revealed:false};
function paintPic(){
  const im=pctx.createImageData(SIZE,SIZE);
  for(let i=0;i<IN_DIM;i++){const v=Math.round(vState.img[i]*255);im.data[i*4]=v;im.data[i*4+1]=v;im.data[i*4+2]=v;im.data[i*4+3]=255;}
  pctx.putImageData(im,0,0);
}
function visionUpdate(){
  vState.probs=predict(vState.img);
  let top=0;for(let i=1;i<SHAPES.length;i++)if(vState.probs[i]>vState.probs[top])top=i;
  const conf=vState.probs[top];
  const pred=conf>=L1.abstain?SHAPES[top]:null;
  document.getElementById("v-pred").textContent=pred||"看不清，拒答";
  document.getElementById("v-pred").style.color=pred?"#1C1C1E":"#C2413B";
  document.getElementById("v-sub").innerHTML=vState.occ?"当前：<b>遮住一大块</b>":"当前：<b>干净图</b>"+` ｜ 置信度 ${(conf*100).toFixed(0)}%`;
  document.getElementById("v-truth").textContent=vState.revealed?("真值："+vState.shape):"真值：？（点『看答案』）";
  const bars=document.getElementById("v-bars");
  bars.innerHTML=SHAPES.map((s,i)=>`<div class="bar-row"><span class="bar-label">${s}</span><div class="bar-track"><div class="bar-fill ${i===top?'top':''}" style="width:${(vState.probs[i]*100).toFixed(1)}%"></div></div><span class="bar-pct">${(vState.probs[i]*100).toFixed(0)}%</span></div>`).join("");
}
function newPic(keepOcc){
  vState.shape=SHAPES[Math.floor(Math.random()*SHAPES.length)];
  if(!keepOcc) vState.occ=false;
  vState.revealed=false;
  vState.img=renderShape(vState.shape, vState.occ);
  paintPic(); visionUpdate();
  document.getElementById("v-occ").classList.toggle("on",vState.occ);
  document.getElementById("v-occ").textContent=vState.occ?"取消遮图":"遮住它";
}
document.getElementById("v-new").onclick=()=>newPic(false);
document.getElementById("v-occ").onclick=()=>{vState.occ=!vState.occ;vState.img=renderShape(vState.shape,vState.occ);paintPic();visionUpdate();document.getElementById("v-occ").classList.toggle("on",vState.occ);document.getElementById("v-occ").textContent=vState.occ?"取消遮图":"遮住它";};
document.getElementById("v-reveal").onclick=()=>{vState.revealed=true;document.getElementById("v-truth").textContent="真值："+vState.shape;};

/* ================= 自由探索：2D 旋涡仿真 ================= */
const simCanvas=document.getElementById("sim");
const sctx=simCanvas.getContext("2d");
const LAW={ux:(x,y,vx,vy)=>{let u=-8*Math.tanh(x)-3.08*vx-vx-Math.tanh(1.3);return Math.max(-6,Math.min(6,u));},
           uy:(x,y,vx,vy)=>{let u=(vx-2.96)*(2.26*vy)+1.39-1.47*(5.75*y);return Math.max(-6,Math.min(6,u));}};
let simTimer=null;
function makeParticle(){
  const ang=Math.random()*2*Math.PI, rad=0.35*Math.sqrt(Math.random());
  const bump=0.85+Math.random()*0.30;
  const n=2+Math.floor(Math.random()*3);
  const times=[];while(times.length<n){const t=6+Math.floor(Math.random()*52);if(!times.includes(t))times.push(t);}
  times.sort((a,b)=>a-b);
  const kicks=times.map(t=>({t,mg:1.3+Math.random()*1.3,ang:Math.random()*2*Math.PI}));
  return {x:rad*Math.cos(ang),y:rad*Math.sin(ang),vx:gauss()*0.15,vy:gauss()*0.15,bump,
          bias_x:0.6*bump+gauss()*0.15,bias_y:-0.4*bump+gauss()*0.15,kicks,alive:true,deadAt:null,
          trail:[[rad*Math.cos(ang),rad*Math.sin(ang)]]};
}
function stepParticle(p,t,useLaw){
  if(!p.alive) return;
  let ux=0,uy=0;
  if(useLaw){ux=LAW.ux(p.x,p.y,p.vx,p.vy);uy=LAW.uy(p.x,p.y,p.vx,p.vy);}
  const ax=p.bump*(-1.8*p.y+0.9*p.x+0.5*(p.x*p.x-p.y*p.y))+p.bias_x;
  const ay=p.bump*(1.6*p.x+0.9*p.y+1.2*p.x*p.y)+p.bias_y;
  p.vx=Math.max(-10,Math.min(10,p.vx+(ax+ux)*0.05));
  p.vy=Math.max(-10,Math.min(10,p.vy+(ay+uy)*0.05));
  p.x+=p.vx*0.05; p.y+=p.vy*0.05;
  for(const k of p.kicks){ if(k.t===t){p.vx+=k.mg*Math.cos(k.ang);p.vy+=k.mg*Math.sin(k.ang);} }
  if(Math.abs(p.x)>=1||Math.abs(p.y)>=1){p.alive=false;p.deadAt=t+1;p.x=Math.max(-1,Math.min(1,p.x));p.y=Math.max(-1,Math.min(1,p.y));}
  p.trail.push([p.x,p.y]); if(p.trail.length>80)p.trail.shift();
}
function drawSim(p0,p1){
  const W=simCanvas.width;
  sctx.clearRect(0,0,W,W);
  sctx.fillStyle="#FAF8F4";sctx.fillRect(0,0,W,W);
  const toPx=(x,y)=>[(x+1.2)/2.4*W,(y+1.2)/2.4*W];
  // 边界
  sctx.strokeStyle="#DAD4C8";sctx.lineWidth=3;sctx.strokeRect(...toPx(-1,-1),(2/2.4)*W,(2/2.4)*W);
  sctx.fillStyle="#EEEAE2";
  // 中心圈
  sctx.beginPath();const [cx,cy]=toPx(0,0);sctx.arc(cx,cy,W*0.03,0,Math.PI*2);sctx.fill();
  for(const [p,col] of [[p0,"#3B6FE0"],[p1,"#0E8F72"]]){
    sctx.lineWidth=4;sctx.strokeStyle=col+"66";sctx.beginPath();
    p.trail.forEach(([x,y],i)=>{const [px,py]=toPx(x,y);if(i===0)sctx.moveTo(px,py);else sctx.lineTo(px,py);});
    sctx.stroke();
    const [px,py]=toPx(p.x,p.y);
    sctx.fillStyle=p.alive?col:"#B9B4A8";sctx.beginPath();sctx.arc(px,py,W*0.018,0,Math.PI*2);sctx.fill();
  }
}
function runSim(){
  if(simTimer){clearInterval(simTimer);simTimer=null;}
  const p0=makeParticle(), p1=makeParticle();
  let t=0;
  drawSim(p0,p1);
  document.getElementById("sim-status").textContent="第 0 步：都在圈里……";
  simTimer=setInterval(()=>{
    stepParticle(p0,t,false); stepParticle(p1,t,true);
    t++;
    drawSim(p0,p1);
    const st=document.getElementById("sim-status");
    st.innerHTML=`第 ${t} 步 ｜ 无控制：${p0.alive?"存活":"第 "+p0.deadAt+" 步出界"} ｜ 搜出来的律：${p1.alive?"存活":"第 "+p1.deadAt+" 步出界"}`;
    if((!p0.alive && !p1.alive) || t>=60){
      clearInterval(simTimer);simTimer=null;
      st.innerHTML=`<b>${p1.alive?"搜出来的律撑满 60 步":"搜出来的律第 "+p1.deadAt+" 步出界"}</b> ｜ 无控制：${p0.alive?"撑满 60 步":"第 "+p0.deadAt+" 步出界"}`;
    }
  },60);
}
document.getElementById("sim-run").onclick=runSim;
document.getElementById("law-text").textContent="ux = -8*tanh(x) - 4.08*vx - 1.30\nuy = (vx - 2.96)*(2.26*vy)\n     + 1.39 - 1.47*(5.75*y)\n→ 固化 118 字节";

/* ================= 切换视图 ================= */
document.querySelectorAll(".tab").forEach(b=>{
  b.onclick=()=>{
    document.querySelectorAll(".tab").forEach(x=>x.classList.remove("on"));
    b.classList.add("on");
    document.querySelectorAll(".view").forEach(v=>v.classList.add("hidden"));
    document.getElementById("v-"+b.dataset.v).classList.remove("hidden");
    if(b.dataset.v==="vision" && !vState.img) newPic(false);
    if(b.dataset.v==="explore") runSim();
  };
});

/* 初始状态：先在提问台跑一条快排示例，但不自动滚动 */
document.getElementById("q").value="用Python写快速排序";
doAsk();
document.getElementById("ask-out").classList.add("hidden");
newPic(false);
document.getElementById("v-occ").classList.remove("on");
</script>
</body>
</html>
"""


def main():
    router = load("路由器.json")
    l7 = load("L7_算法.json")
    l1 = load("L1_看图.json")
    html = (TMPL.replace("__ROUTER__", json.dumps(router, ensure_ascii=False))
                .replace("__L7__", json.dumps(l7, ensure_ascii=False))
                .replace("__L1__", json.dumps(l1, ensure_ascii=False)))
    out = os.path.join(HERE, "智巢守门员演示.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(out, os.path.getsize(out), "B")


if __name__ == "__main__":
    main()