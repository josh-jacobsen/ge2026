# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: -all
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
# ---

# %% [markdown]
# # 18 – Campaign effort in 2026, 13 Auckland seats: a browsable web page
# Builds one self-contained HTML page (`data/geo/campaign_effort_auckland.html`, gitignored; open it in any browser, no server or
# internet needed) from the same data as notebook 17: the four focus seats against nine other Auckland seats, 2026 only.
#
# **Four views, one set of controls**
# * **By seat**: a ranked bar chart. Door and phone are stacked when both are on. Choose the measure (attempts, contacts, meaningful
#   interactions), count or **per 100 valid party votes** (so a bigger seat does not look busier), and how many of the final weeks to count.
# * **Over time**: weekly effort by weeks to election, one line per seat (focus seats black with their own marker, the nine others grey),
#   or each seat's cumulative share of its own campaign. Pick a seat to highlight.
# * **Rates**: contact rate and meaningful rate, door and phone side by side, hidden where there are too few contacts (you set the minimum).
# * **Green result**: effort beside each seat's 2026 Green party vote or its change since 2023. Optionally leave out the two highest-effort
#   seats, which carry most of the pattern.
#
# The table underneath follows the same settings. Hover for exact values.
#
# **Sensitive**: the page embeds internal campaign data. It is gitignored under `data/geo/*.html`; keep it local and do not share or upload it.
# This notebook is committed without outputs and with no campaign figures in its text.

# %%
import json, sys
from pathlib import Path

ROOT = Path.cwd() if (Path.cwd() / "src").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
import campaign, electorates, vote_scope

OUT = ROOT / "data" / "geo" / "campaign_effort_auckland.html"
FOCUS = list(campaign.SEATS.values())
OTHERS = list(campaign.COMPARISON_SEATS.values())
ALL13 = FOCUS + OTHERS
CHANNELS = list(campaign.CHANNELS)           # door_knocking, phone_calls

# %% [markdown]
# ## 1. Data
# Weekly rows for 13 seats, 2026, through election week: `[seat, channel, weeks to election, week start, attempts, contacts, meaningful]`.
# Per seat: valid party votes (final count, all votes) and the Green party vote 2026 and 2023 (2023 matched to the 2026 seats, as in notebooks 16 and 17).

# %%
eff = campaign.load_all(include_comparison=True)
eff26 = eff[eff.year == 2026]
assert set(eff26.seat) == set(ALL13)

pv = vote_scope.load("stg_party_votes", "all", "final")
votes = pv[pv.election_year == 2026].groupby("electorate").votes.sum().reindex(ALL13)
assert votes.notna().all(), votes[votes.isna()].index.tolist()
pva = electorates.align_2023(pv)
gv = pva[pva.party == "Green Party"].groupby(["election_year", "electorate"]).votes.sum()
tv = pva.groupby(["election_year", "electorate"]).votes.sum()
share = (gv / tv * 100).unstack("election_year").reindex(ALL13)
rel = pd.read_csv(ROOT / "data/reference/electorate_relationships_2026.csv").set_index("electorate_2026")

seats = [{"name": s, "focus": s in FOCUS, "votes": int(votes[s]), "green26": round(float(share.loc[s, 2026]), 3),
          "green23": round(float(share.loc[s, 2023]), 3), "comparable": bool(rel.comparable[s])} for s in ALL13]
rows = [[ALL13.index(r.seat), CHANNELS.index(r.channel), int(r.weeks_to_election), r.week_start.isoformat(),
         int(r.attempts), int(r.contacts), int(r.meaningful)] for r in eff26.itertuples()]
data = {"seats": seats, "channels": [campaign.CHANNELS[c] for c in CHANNELS], "last": int(eff26.weeks_to_election.max()), "rows": rows}
assert sum(r[4] for r in rows) == eff26.attempts.sum()
print(len(rows), "weekly rows,", len(seats), "seats; weeks to election 0 to", data["last"])

# %% [markdown]
# ## 2. The page

# %%
HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Campaign effort, 13 Auckland seats</title>
<style>
:root{--bg:#fbfbfa;--fg:#1d1d1d;--mute:#6b6b6b;--card:#fff;--line:#d9d9d6;--grid:#ececea;--door:#444;--phone:#a8a8a8;--other:#b4b4b4;--grn:#098137;--grnl:#a8d5ba;--accent:#2a6fdb;--hi:#e07b00}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#ececec;--mute:#9a9a9a;--card:#1f1f1f;--line:#3a3a3a;--grid:#2b2b2b;--door:#cfcfcf;--phone:#767676;--other:#5c5c5c;--grn:#2fae63;--grnl:#2a5a3d;--accent:#6fa3f5;--hi:#ffa133}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1200px;margin:0 auto;padding:16px}
h1{font-size:20px;margin:0 0 2px}
.sub{color:var(--mute);margin:0 0 12px}
.warn{background:var(--card);border:1px solid var(--line);border-left:4px solid #d97706;border-radius:6px;padding:8px 12px;margin:0 0 12px;font-size:13px}
.controls{display:flex;flex-wrap:wrap;gap:10px 18px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin-bottom:12px}
.ctl{display:flex;flex-direction:column;gap:3px}
.ctl>label,.ctl>span.l{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
select,input[type=number]{font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:4px 6px}
input[type=number]{width:80px}
.seg{display:flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}
.seg button{font:inherit;color:var(--fg);background:var(--bg);border:0;border-right:1px solid var(--line);padding:4px 10px;cursor:pointer}
.seg button:last-child{border-right:0}
.seg button[aria-pressed=true]{background:var(--accent);color:#fff}
.chk{display:flex;align-items:center;height:28px}.chk label{display:flex;gap:6px;align-items:center;font-size:14px;color:var(--fg);text-transform:none;letter-spacing:0}
.panel{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.panel h2{font-size:14px;margin:0 0 2px}
.leg{font-size:12px;color:var(--mute);margin:2px 0 4px;display:flex;flex-wrap:wrap;gap:4px 14px}
.leg i{display:inline-block;vertical-align:middle;margin-right:4px}
.sum{font-size:13px;margin:6px 2px 0}
svg{width:100%;height:auto;display:block}
svg text{fill:var(--mute);font-size:11px}
svg text.nm{fill:var(--fg);font-size:12px}
svg text.nmb{fill:var(--fg);font-size:12px;font-weight:700}
svg text.val{fill:var(--fg);font-size:11px}
.axis{stroke:var(--line)}.gl{stroke:var(--grid)}
.hit{fill:transparent}.hit:hover{fill:rgba(128,128,128,.12)}
#tip{position:fixed;pointer-events:none;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:6px 8px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.2);display:none;z-index:5;max-width:300px}
#tip b{display:block;margin-bottom:2px}
table{border-collapse:collapse;width:100%;margin-top:12px;background:var(--card);border:1px solid var(--line);font-size:13px}
th,td{padding:4px 8px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
th{color:var(--mute);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.04em}
tr.f td:first-child{font-weight:700}
tr.tt td{font-weight:600;background:rgba(128,128,128,.08)}
.note{color:var(--mute);font-size:12px;margin-top:8px}
</style></head><body><main>
<h1>Campaign effort in 2026: four focus seats and nine other Auckland seats</h1>
<p class="sub" id="sub"></p>
<p class="warn"><b>Sensitive.</b> Internal campaign data embedded in this file. Keep it local; do not share or upload it.</p>
<div class="controls" id="controls">
 <div class="ctl" data-views="rank time rates green"><span class="l">View</span><div class="seg" id="view"></div></div>
 <div class="ctl" data-views="rank time green"><span class="l">Channel</span><div class="seg" id="ch"></div></div>
 <div class="ctl" data-views="rank time green"><label for="metric">Measure</label><select id="metric"></select></div>
 <div class="ctl" data-views="rank time green" id="perctl"><span class="l">Scale</span><div class="seg" id="per"></div></div>
 <div class="ctl" data-views="rank time rates green"><label for="win">Weeks counted</label><select id="win"></select></div>
 <div class="ctl" data-views="rank rates"><label for="sort">Sort</label><select id="sort"></select></div>
 <div class="ctl" data-views="time"><span class="l">Over time</span><div class="seg" id="cum"></div></div>
 <div class="ctl" data-views="time"><label for="hi">Highlight a seat</label><select id="hi"></select></div>
 <div class="ctl" data-views="rates"><span class="l">Rate</span><div class="seg" id="rate"></div></div>
 <div class="ctl" data-views="rates"><label for="minC">Hide rates under (contacts)</label><input type="number" id="minC" min="1" step="1" value="100"></div>
 <div class="ctl" data-views="green"><span class="l">Green result</span><div class="seg" id="yv"></div></div>
 <div class="ctl" data-views="rank time green"><span class="l">Seats</span><div class="chk"><label><input type="checkbox" id="drop"> Leave out the two highest-effort</label></div></div>
</div>
<div class="panel"><h2 id="ttl"></h2><div class="leg" id="leg"></div><div id="chart"></div><p class="sum" id="sum"></p></div>
<div id="tip"></div>
<table id="tbl"></table>
<p class="note" id="note"></p>
</main>
<script>
const D=__DATA__;
const $=id=>document.getElementById(id);
const fmt=n=>n==null||isNaN(n)?'–':Number(n).toLocaleString('en-NZ');
const f1=n=>n==null||!isFinite(n)?'–':n.toFixed(1);
const MET={att:{label:'Attempts',f:'a'},con:{label:'Contacts',f:'c'},mi:{label:'Meaningful interactions',f:'m'}};
const CH=[{k:'both',label:'Both'},{k:0,label:'Door knocking'},{k:1,label:'Phone calls'}];
const S={view:'rank',ch:'both',metric:'att',per:'per100',win:'all',sort:'value',hi:'',cum:'weekly',rate:'cr',minC:100,yv:'share',drop:false};
const NS=D.seats.length,FOCUS=D.seats.map((s,i)=>s.focus?i:-1).filter(i=>i>=0),SHAPES=['circle','square','triangle','pentagon'];
const shapeOf=i=>{const k=FOCUS.indexOf(i);return k<0?'circle':SHAPES[k]};
const WINS=[['all','Whole campaign'],[12,'Last 12 weeks to election'],[6,'Last 6 weeks'],[3,'Last 3 weeks']];
const BY=D.seats.map(()=>[{},{}]);
for(const [s,c,w,date,a,con,m] of D.rows)BY[s][c][w]={a,c:con,m,date};
const win=()=>S.win==='all'?Infinity:Number(S.win);
const winLabel=()=>S.win==='all'?'whole campaign':'last '+S.win+' weeks to election (weeks 0 to '+(S.win-1)+')';
const chName=()=>S.ch==='both'?'door knocking + phone calls':D.channels[S.ch].toLowerCase();
function agg(seat,ch,w){const o={a:0,c:0,m:0};for(const k of(ch==='both'?[0,1]:[ch])){const t=BY[seat][k];for(const x in t)if(Number(x)<w){o.a+=t[x].a;o.c+=t[x].c;o.m+=t[x].m}}return o}
const scaled=(seat,v)=>S.per==='per100'?v/D.seats[seat].votes*100:v;
const val=(seat,ch)=>scaled(seat,agg(seat,ch,win())[MET[S.metric].f]);
const unit=()=>S.per==='per100'?'per 100 valid party votes':'count';
function median(a){const b=a.filter(x=>x!=null).sort((x,y)=>x-y),n=b.length;return n?(n%2?b[(n-1)/2]:(b[n/2-1]+b[n/2])/2):null}
function niceScale(v){if(!(v>0))return{mx:1,step:.25};const raw=v/5,p=Math.pow(10,Math.floor(Math.log10(raw))),f=raw/p,st=(f<=1?1:f<=2?2:f<=5?5:10)*p;return{mx:Math.ceil(v/st-1e-9)*st,step:st}}
const niceMax=v=>niceScale(v).mx;
function ticks(mx){const st=niceScale(mx).step,o=[];for(let t=0;t<=mx+st*1e-6;t+=st)o.push(+t.toFixed(6));return o}
const tk=v=>fmt(Math.round(v*10)/10);
function shape(kind,x,y,r,at){x=+x.toFixed(1);y=+y.toFixed(1);
  if(kind==='square')return `<rect x="${x-r}" y="${y-r}" width="${2*r}" height="${2*r}" ${at}/>`;
  if(kind==='triangle')return `<polygon points="${x},${y-r*1.2} ${x+r*1.15},${y+r*.85} ${x-r*1.15},${y+r*.85}" ${at}/>`;
  if(kind==='pentagon'){const p=[];for(let k=0;k<5;k++){const a=-Math.PI/2+k*2*Math.PI/5;p.push((x+r*1.15*Math.cos(a)).toFixed(1)+','+(y+r*1.15*Math.sin(a)).toFixed(1))}return `<polygon points="${p.join(' ')}" ${at}/>`}
  return `<circle cx="${x}" cy="${y}" r="${r}" ${at}/>`}
const swatch=(kind,fill,stroke)=>`<svg width="14" height="14" viewBox="0 0 14 14" style="display:inline-block;vertical-align:middle;margin-right:4px;width:14px">${shape(kind,7,7,4.5,`fill="${fill}" stroke="${stroke||'none'}"`)}</svg>`;

// order of seats for the rank view and the table
function totalFor(i){return S.ch==='both'?val(i,0)+val(i,1):val(i,S.ch)}
function rankOf(){const o=[...Array(NS).keys()].sort((a,b)=>totalFor(b)-totalFor(a)||a-b),r={};o.forEach((s,k)=>r[s]=k+1);return r}
function rateOf(i,ch){const g=agg(i,ch,win());const num=S.rate==='cr'?g.c:g.m,den=S.rate==='cr'?g.a:g.c;return{r:den?num/den*100:null,c:g.c,den}}
function activeSet(){const all=[...Array(NS).keys()];if(!S.drop||S.view==='rates')return all;const top=[...all].sort((a,b)=>totalFor(b)-totalFor(a)).slice(0,2);return all.filter(i=>!top.includes(i))}
const groups=()=>{const a=activeSet();return{f:a.filter(i=>D.seats[i].focus),o:a.filter(i=>!D.seats[i].focus)}};
function seatOrder(){
  let o=activeSet();
  if(S.sort==='az')o.sort((a,b)=>D.seats[a].name.localeCompare(D.seats[b].name));
  else{const key=S.view==='rates'?(i=>{const r=rateOf(i,1);return r.c>=S.minC&&r.r!=null?r.r:-1}):totalFor;o.sort((a,b)=>key(b)-key(a)||a-b);
    if(S.sort==='focus')o.sort((a,b)=>(D.seats[b].focus-D.seats[a].focus))}
  return o}

/* ---------------- views ---------------- */
function rankView(){
  const order=seatOrder(),rk=rankOf(),stacked=S.ch==='both';
  const W=1000,rowH=30,L=160,R=80,T=10,B=30,H=T+rowH*order.length+B,pw=W-L-R;
  const vs=order.map(i=>stacked?[val(i,0),val(i,1)]:[val(i,S.ch)]);
  const mx=niceMax(Math.max(...vs.map(v=>v.reduce((x,y)=>x+y,0)))*1.02),X=v=>L+v/mx*pw;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="effort by seat">`;
  for(const t of ticks(mx)){const x=X(t);s+=`<line class="gl" x1="${x}" x2="${x}" y1="${T}" y2="${H-B}"/><text x="${x}" y="${H-B+14}" text-anchor="middle">${tk(t)}</text>`}
  s+=`<text x="${L+pw/2}" y="${H-3}" text-anchor="middle">${MET[S.metric].label.toLowerCase()}, ${unit()}</text>`;
  order.forEach((i,k)=>{
    const y=T+k*rowH,sd=D.seats[i],v=vs[k],mid=y+rowH/2;let x0=L;
    v.forEach((val_,j)=>{const w=val_/mx*pw,col=stacked?(j===0?'var(--door)':'var(--phone)'):(S.ch===0?'var(--door)':'var(--phone)');
      s+=`<rect x="${x0.toFixed(1)}" y="${y+5}" width="${Math.max(0,w).toFixed(1)}" height="${rowH-10}" fill="${col}"${sd.focus?' stroke="var(--fg)" stroke-width="1.2"':''}/>`;x0+=w});
    const total=v.reduce((a,b)=>a+b,0);
    s+=`<text class="val" x="${x0+5}" y="${mid+4}">${S.per==='per100'?f1(total):fmt(Math.round(total))}</text>`;
    s+=sd.focus?shape(shapeOf(i),14,mid,5,'fill="var(--fg)"'):'';
    s+=`<text class="${sd.focus?'nmb':'nm'}" x="${sd.focus?26:8}" y="${mid+4}">${sd.name}</text>`;
    s+=`<text x="${L-6}" y="${mid+4}" text-anchor="end" style="font-size:10px">${rk[i]}</text>`;
    s+=`<rect class="hit" data-kind="rank" data-seat="${i}" x="0" y="${y}" width="${W}" height="${rowH}"/>`});
  return s+'</svg>'}
function rankLegend(){
  let h=S.ch==='both'?`<span><i style="width:12px;height:12px;background:var(--door);display:inline-block"></i>Door knocking</span><span><i style="width:12px;height:12px;background:var(--phone);display:inline-block"></i>Phone calls</span>`:'';
  h+=FOCUS.map(i=>`<span>${swatch(shapeOf(i),'var(--fg)')}${D.seats[i].name} (focus)</span>`).join('');
  return h+'<span>Outlined bars = focus seats. Small number = rank (1 = most).</span>'}
function groupSummary(){
  const g=groups(),f=g.f.map(totalFor),o=g.o.map(totalFor);
  const mf=median(f),mo=median(o),show=v=>S.per==='per100'?f1(v):fmt(Math.round(v));
  return `Median of the ${g.f.length} focus seats: <b>${show(mf)}</b> · median of the ${g.o.length} others: <b>${show(mo)}</b> · focus ÷ others: <b>${(mf/mo).toFixed(2)}</b> (${MET[S.metric].label.toLowerCase()}, ${unit()}, ${chName()}, ${winLabel()}${S.drop?'; two highest-effort seats left out':''})`}

function weeksList(){const top=S.win==='all'?D.last:Math.min(D.last,S.win-1),o=[];for(let w=top;w>=0;w--)o.push(w);return o}
function weekVal(seat,w){const f=MET[S.metric].f;let v=0;for(const k of(S.ch==='both'?[0,1]:[S.ch])){const r=BY[seat][k][w];if(r)v+=r[f]}return v}
function cumSeries(seat){const f=MET[S.metric].f,chs=S.ch==='both'?[0,1]:[S.ch];let tot=0;for(const k of chs)for(const w in BY[seat][k])tot+=BY[seat][k][w][f];
  const out={};let run=0;for(let w=D.last;w>=0;w--){run+=weekVal(seat,w);out[w]=tot?run/tot*100:null}return out}
function timeSeries(){const ws=weeksList(),cum=S.cum==='cum';
  return D.seats.map((s,i)=>{const c=cum?cumSeries(i):null;return Object.fromEntries(ws.map(w=>[w,cum?c[w]:scaled(i,weekVal(i,w))]))})}
function timeView(){
  const ws=weeksList(),n=ws.length,ser=timeSeries(),cum=S.cum==='cum',act=activeSet();
  const W=1000,H=430,L=56,R=16,T=10,B=40,pw=W-L-R,ph=H-T-B;
  let mx=cum?100:niceMax(Math.max(1e-9,...act.flatMap(i=>ws.map(w=>ser[i][w]||0)))*1.04);
  const X=k=>L+(n>1?pw*k/(n-1):pw/2),Y=v=>T+ph-v/mx*ph;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="effort over time">`;
  for(const t of ticks(mx)){const y=Y(t);s+=`<line class="gl" x1="${L}" x2="${W-R}" y1="${y}" y2="${y}"/><text x="${L-6}" y="${y+4}" text-anchor="end">${cum?Math.round(t)+'%':tk(t)}</text>`}
  s+=`<line class="axis" x1="${L}" x2="${W-R}" y1="${T+ph}" y2="${T+ph}"/>`;
  const every=n>30?5:n>14?2:1;
  ws.forEach((w,k)=>{if(w%every===0||w===0)s+=`<text x="${X(k)}" y="${H-B+15}" text-anchor="middle">${w}</text>`});
  s+=`<text x="${L+pw/2}" y="${H-5}" text-anchor="middle">weeks to election (0 = election week)</text>`;
  const hiI=S.hi===''||!act.includes(Number(S.hi))?-1:Number(S.hi);
  const path=i=>ws.map((w,k)=>(k?'L':'M')+X(k).toFixed(1)+' '+Y(ser[i][w]==null?0:ser[i][w]).toFixed(1)).join('');
  const others=act.filter(i=>!D.seats[i].focus&&i!==hiI);
  for(const i of others)s+=`<path d="${path(i)}" fill="none" stroke="var(--other)" stroke-width="1.2"/>`;
  for(const i of FOCUS.filter(i=>act.includes(i)))if(i!==hiI){s+=`<path d="${path(i)}" fill="none" stroke="var(--fg)" stroke-width="1.6"/>`;
    ws.forEach((w,k)=>{if(n<=30||k%2===0)s+=shape(shapeOf(i),X(k),Y(ser[i][w]||0),3,'fill="var(--fg)"')})}
  if(hiI>=0){s+=`<path d="${path(hiI)}" fill="none" stroke="var(--hi)" stroke-width="2.6"/>`;
    ws.forEach((w,k)=>{s+=shape(D.seats[hiI].focus?shapeOf(hiI):'circle',X(k),Y(ser[hiI][w]||0),3.4,'fill="var(--hi)"')})}
  ws.forEach((w,k)=>{const x0=X(k)-(n>1?pw/(n-1)/2:pw/2);s+=`<rect class="hit" data-kind="time" data-w="${w}" x="${x0.toFixed(1)}" y="${T}" width="${(n>1?pw/(n-1):pw).toFixed(1)}" height="${ph}"/>`});
  return s+'</svg>'}
function timeLegend(){
  let h=FOCUS.map(i=>`<span>${swatch(shapeOf(i),'var(--fg)')}${D.seats[i].name}</span>`).join('');
  h+=`<span><i style="width:18px;height:3px;background:var(--other);display:inline-block"></i>the other seats</span>`;
  if(S.hi!=='')h+=`<span><i style="width:18px;height:3px;background:var(--hi);display:inline-block"></i>${D.seats[S.hi].name} (highlighted)</span>`;
  return h}

function ratesView(){
  const order=seatOrder(),W=1000,rowH=40,L=160,R=120,T=10,B=30,H=T+rowH*NS+B,pw=W-L-R;
  const rs=order.map(i=>[rateOf(i,0),rateOf(i,1)]);
  const ok=r=>r.c>=S.minC&&r.r!=null;
  const mx=niceMax(Math.max(1,...rs.flatMap(p=>p.filter(ok).map(r=>r.r)))*1.05),X=v=>L+v/mx*pw;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="rates by seat">`;
  for(const t of ticks(mx)){const x=X(t);s+=`<line class="gl" x1="${x}" x2="${x}" y1="${T}" y2="${H-B}"/><text x="${x}" y="${H-B+14}" text-anchor="middle">${Math.round(t*10)/10}%</text>`}
  s+=`<text x="${L+pw/2}" y="${H-3}" text-anchor="middle">${S.rate==='cr'?'contact rate (contacts ÷ attempts)':'meaningful rate (meaningful interactions ÷ contacts)'}, ${winLabel()}</text>`;
  order.forEach((i,k)=>{const y=T+k*rowH,sd=D.seats[i],mid=y+rowH/2;
    rs[k].forEach((r,j)=>{const by=y+6+j*14,col=j===0?'var(--door)':'var(--phone)';
      if(ok(r)){s+=`<rect x="${L}" y="${by}" width="${(r.r/mx*pw).toFixed(1)}" height="12" fill="${col}"${sd.focus?' stroke="var(--fg)" stroke-width="1"':''}/><text class="val" x="${X(r.r)+5}" y="${by+10}">${f1(r.r)}%</text>`}
      else s+=`<text x="${L+4}" y="${by+10}" style="font-style:italic">${r.c<S.minC?'under '+S.minC+' contacts ('+fmt(r.c)+')':'no attempts'}</text>`});
    s+=sd.focus?shape(shapeOf(i),14,mid,5,'fill="var(--fg)"'):'';
    s+=`<text class="${sd.focus?'nmb':'nm'}" x="${sd.focus?26:8}" y="${mid+4}">${sd.name}</text>`;
    s+=`<rect class="hit" data-kind="rates" data-seat="${i}" x="0" y="${y}" width="${W}" height="${rowH}"/>`});
  return s+'</svg>'}
function ratesLegend(){return `<span><i style="width:12px;height:12px;background:var(--door);display:inline-block"></i>Door knocking</span><span><i style="width:12px;height:12px;background:var(--phone);display:inline-block"></i>Phone calls</span><span>Outlined bars = focus seats. Hidden where a seat has under ${S.minC} contacts in the weeks counted.</span>`}
function ratesSummary(){
  const pool=(set,ch)=>{let a=0,c=0,m=0;for(const i of set){const g=agg(i,ch,win());a+=g.a;c+=g.c;m+=g.m}return{a,c,m}};
  const foc=FOCUS,oth=[...Array(NS).keys()].filter(i=>!D.seats[i].focus),pr=g=>S.rate==='cr'?(g.a?g.c/g.a*100:null):(g.c?g.m/g.c*100:null);
  return `Pooled, phone calls: focus seats <b>${f1(pr(pool(foc,1)))}%</b>, nine others <b>${f1(pr(pool(oth,1)))}%</b> · door knocking: focus seats <b>${f1(pr(pool(foc,0)))}%</b>, nine others <b>${f1(pr(pool(oth,0)))}%</b>. Rates depend on who is called and how many times, so they are not a measure of how good a campaign was.`}

function pearson(p){const n=p.length;if(n<3)return null;const mx=p.reduce((a,b)=>a+b[0],0)/n,my=p.reduce((a,b)=>a+b[1],0)/n;
  let sxy=0,sxx=0,syy=0;for(const[x,y]of p){sxy+=(x-mx)*(y-my);sxx+=(x-mx)**2;syy+=(y-my)**2}return sxx&&syy?sxy/Math.sqrt(sxx*syy):null}
function greenPoints(){let ids=[...Array(NS).keys()];
  const eff=totalFor;ids=activeSet();
  return ids.map(i=>({i,x:eff(i),y:S.yv==='share'?D.seats[i].green26:D.seats[i].green26-D.seats[i].green23}))}
function greenView(){
  const P=greenPoints(),W=1000,H=470,L=64,R=24,T=14,B=46,pw=W-L-R,ph=H-T-B;
  const xm=niceMax(Math.max(...P.map(p=>p.x))*1.06);
  let y0=Math.min(...P.map(p=>p.y)),y1=Math.max(...P.map(p=>p.y));const pad=(y1-y0)*.12||1;y0=Math.floor((Math.min(y0,S.yv==='chg'?0:y0)-pad)*2)/2;y1=Math.ceil((Math.max(y1,S.yv==='chg'?0:y1)+pad)*2)/2;
  const X=v=>L+v/xm*pw,Y=v=>T+ph-(v-y0)/(y1-y0)*ph;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="effort and Green result">`;
  for(const t of ticks(xm)){const x=X(t);s+=`<line class="gl" x1="${x}" x2="${x}" y1="${T}" y2="${T+ph}"/><text x="${x}" y="${T+ph+15}" text-anchor="middle">${tk(t)}</text>`}
  const yst=niceScale(y1-y0).step;for(let v=Math.ceil(y0/yst-1e-9)*yst;v<=y1+1e-9;v+=yst){const y=Y(v);s+=`<line class="gl" x1="${L}" x2="${W-R}" y1="${y}" y2="${y}"/><text x="${L-6}" y="${y+4}" text-anchor="end">${(Math.round(v*100)/100)}${S.yv==='chg'?'':'%'}</text>`}
  if(S.yv==='chg'&&y0<0&&y1>0)s+=`<line x1="${L}" x2="${W-R}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--fg)" stroke-width=".8"/>`;
  s+=`<line class="axis" x1="${L}" x2="${W-R}" y1="${T+ph}" y2="${T+ph}"/>`;
  s+=`<text x="${L+pw/2}" y="${H-6}" text-anchor="middle">${MET[S.metric].label.toLowerCase()} ${S.per==='per100'?'per 100 valid party votes':'(count)'}, ${chName()}, ${winLabel()}</text>`;
  s+=`<text transform="translate(14 ${T+ph/2}) rotate(-90)" text-anchor="middle">${S.yv==='share'?'Green party vote 2026 (%)':'change in Green party vote 2023 → 2026 (points)'}</text>`;
  const placed=[],hit=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;   // labels: nudge up or down until they clear the ones already placed
  const lab=new Map();for(const p of[...P].sort((a,b)=>D.seats[b.i].focus-D.seats[a.i].focus||b.x-a.x)){
    const x=X(p.x)+9,y=Y(p.y)+4,w=D.seats[p.i].name.length*6.4;let best=0;
    for(const dy of[0,13,-13,26,-26,39,-39]){const box={x,y:y+dy-10,w,h:12};if(!placed.some(q=>hit(box,q))){best=dy;break}}
    placed.push({x,y:y+best-10,w,h:12});lab.set(p.i,best)}
  for(const p of P){const sd=D.seats[p.i],x=X(p.x),y=Y(p.y),dy=lab.get(p.i)||0;
    s+=shape(sd.focus?shapeOf(p.i):'circle',x,y,sd.focus?6.5:5,`fill="${sd.comparable?'var(--grn)':'var(--grnl)'}" stroke="${sd.focus?'var(--fg)':'var(--grn)'}" stroke-width="${sd.focus?1.4:.8}"`);
    s+=`<text class="${sd.focus?'nmb':'nm'}" x="${x+9}" y="${y+4+dy}" style="font-size:11px">${sd.name}</text>`}
  for(const p of P)s+=`<circle class="hit" data-kind="green" data-seat="${p.i}" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="12"/>`;
  return s+'</svg>'}
function greenLegend(){return FOCUS.map(i=>`<span>${swatch(shapeOf(i),'var(--grn)','var(--fg)')}${D.seats[i].name}</span>`).join('')+`<span>${swatch('circle','var(--grnl)','var(--grn)')}light fill = boundaries changed more since 2023</span>`}
function greenSummary(){const P=greenPoints(),r=pearson(P.map(p=>[p.x,p.y]));
  return `Correlation across these ${P.length} seats: <b>${r==null?'–':(r>=0?'+':'')+r.toFixed(2)}</b>. A description of where effort went, not a cause: effort was not spread at random (it went to the strongest Green seats, and a very high share has more room to fall than to rise), and with ${P.length} seats one or two points swing it. Try leaving out the two highest-effort seats.`}

/* ---------------- table, chrome ---------------- */
function table(){
  const order=seatOrder(),rk=rankOf();
  let h=`<tr><th>Seat</th><th>Group</th><th>Attempts</th><th>Contacts</th><th>Meaningful</th><th>${MET[S.metric].label}, ${S.per==='per100'?'per 100 votes':'count'}</th><th>Contact %</th><th>Meaningful %</th><th>Rank</th></tr>`;
  const ch=S.ch;
  for(const i of order){const g=agg(i,ch,win()),sd=D.seats[i];
    h+=`<tr class="${sd.focus?'f':''}"><td>${sd.name}</td><td>${sd.focus?'focus':'other'}</td><td>${fmt(g.a)}</td><td>${fmt(g.c)}</td><td>${fmt(g.m)}</td><td>${S.per==='per100'?f1(totalFor(i)):fmt(Math.round(totalFor(i)))}</td><td>${g.a?f1(g.c/g.a*100)+'%':'–'}</td><td>${g.c?f1(g.m/g.c*100)+'%':'–'}</td><td>${rk[i]}</td></tr>`}
  const g=groups(),f=g.f.map(totalFor),o=g.o.map(totalFor),sh=v=>S.per==='per100'?f1(v):fmt(Math.round(v));
  h+=`<tr class="tt"><td>Median, focus seats (${g.f.length})</td><td></td><td></td><td></td><td></td><td>${sh(median(f))}</td><td></td><td></td><td></td></tr><tr class="tt"><td>Median, other seats (${g.o.length})</td><td></td><td></td><td></td><td></td><td>${sh(median(o))}</td><td></td><td></td><td></td></tr>`;
  $('tbl').innerHTML=h}
function tipFor(el,ev){
  const k=el.dataset.kind,t=$('tip');let h='';
  if(k==='time'){const w=Number(el.dataset.w),ser=timeSeries(),cum=S.cum==='cum';
    h=`<b>${w===0?'Election week':w+' week'+(w===1?'':'s')+' before'}</b>`;
    activeSet().sort((a,b)=>(ser[b][w]||0)-(ser[a][w]||0)).forEach(i=>{const v=ser[i][w];
      h+=`<div style="${D.seats[i].focus?'font-weight:700':''}">${D.seats[i].name}: ${cum?f1(v)+'%':(S.per==='per100'?f1(v):fmt(Math.round(v)))}</div>`})}
  else{const i=Number(el.dataset.seat),sd=D.seats[i];
    h=`<b>${sd.name}${sd.focus?' (focus)':''}</b>`;
    for(const c of[0,1]){const g=agg(i,c,win());h+=`<div>${D.channels[c]}: ${fmt(g.a)} attempts, ${fmt(g.c)} contacts${g.a?' ('+f1(g.c/g.a*100)+'%)':''}, ${fmt(g.m)} meaningful${g.c?' ('+f1(g.m/g.c*100)+'%)':''}</div>`}
    h+=`<div>Valid party votes: ${fmt(sd.votes)}</div><div>Green party vote: ${f1(sd.green26)}% in 2026 (${(sd.green26-sd.green23>=0?'+':'')+f1(sd.green26-sd.green23)} pts vs 2023${sd.comparable?'':', boundaries changed more'})</div>`}
  t.innerHTML=h;t.style.display='block';t.style.left=Math.min(ev.clientX+14,window.innerWidth-320)+'px';t.style.top=Math.min(ev.clientY+14,window.innerHeight-20-t.offsetHeight)+'px'}
const TITLES={rank:'Effort by seat',time:'Effort over time',rates:'Contact and meaningful rates by seat',green:'Effort beside the Green result'};
function render(){
  document.querySelectorAll('#controls .ctl').forEach(c=>{c.style.display=c.dataset.views.split(' ').includes(S.view)?'':'none'});
  $('perctl').style.display=(S.view==='time'&&S.cum==='cum')||S.view==='rates'?'none':'';
  let svg,leg,sum;
  if(S.view==='rank'){svg=rankView();leg=rankLegend();sum=groupSummary()}
  else if(S.view==='time'){svg=timeView();leg=timeLegend();sum=S.cum==='cum'?'Each line is one seat’s cumulative share of its own campaign by this measure, so it compares timing, not size.':groupSummary()}
  else if(S.view==='rates'){svg=ratesView();leg=ratesLegend();sum=ratesSummary()}
  else{svg=greenView();leg=greenLegend();sum=greenSummary()}
  $('chart').innerHTML=svg;$('leg').innerHTML=leg;$('sum').innerHTML=sum;$('ttl').textContent=TITLES[S.view];
  $('sub').textContent=(S.view==='rates'?(S.rate==='cr'?'Contact rate':'Meaningful rate'):MET[S.metric].label)+' · '+(S.view==='rates'?'door knocking and phone calls':chName())+' · '+winLabel()+' · 2026, through election week';
  $('note').textContent='13 of the 71 seats, chosen by where data was supplied (all Auckland), so ranks are among these 13 only. 2026 only: no 2023 data exists for the nine. Per 100 valid party votes means attempts as a percentage of votes cast in the seat; attempts are not people (the same person can be tried several times). Door-knocking exports end 1 to 2 weeks before election week, so a short “last weeks” window shows little door knocking. A missing week means zero or not recorded. Tāmaki is assumed to be the general-roll seat.';
  table()}
function seg(id,items,key){const el=$(id);el.innerHTML=items.map(i=>`<button type="button" data-v="${i.k}" aria-pressed="${String(S[key])===String(i.k)}">${i.label}</button>`).join('');
  el.onclick=e=>{const b=e.target.closest('button');if(!b)return;const it=items.find(x=>String(x.k)===b.dataset.v);S[key]=it.k;el.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render()}}
function init(){
  const q=(typeof location!=='undefined'&&location.hash)?new URLSearchParams(location.hash.slice(1)):new URLSearchParams();
  for(const[k,v]of q){if(!(k in S))continue;S[k]=['minC'].includes(k)||(k==='win'&&v!=='all')?Number(v):k==='drop'?v==='true':(k==='ch'&&v!=='both')?Number(v):v}
  seg('view',[{k:'rank',label:'By seat'},{k:'time',label:'Over time'},{k:'rates',label:'Rates'},{k:'green',label:'Green result'}],'view');
  seg('ch',CH,'ch');seg('per',[{k:'per100',label:'Per 100 votes'},{k:'count',label:'Count'}],'per');
  seg('cum',[{k:'weekly',label:'Weekly'},{k:'cum',label:'Cumulative %'}],'cum');
  seg('rate',[{k:'cr',label:'Contact rate'},{k:'mr',label:'Meaningful rate'}],'rate');
  seg('yv',[{k:'share',label:'Party vote 2026'},{k:'chg',label:'Change since 2023'}],'yv');
  $('metric').innerHTML=Object.entries(MET).map(([k,m])=>`<option value="${k}">${m.label}</option>`).join('');$('metric').value=S.metric;
  $('win').innerHTML=WINS.map(w=>`<option value="${w[0]}">${w[1]}</option>`).join('');$('win').value=String(S.win);
  $('sort').innerHTML='<option value="value">Largest first</option><option value="focus">Focus seats first</option><option value="az">A to Z</option>';$('sort').value=S.sort;
  $('hi').innerHTML='<option value="">None</option>'+D.seats.map((s,i)=>`<option value="${i}">${s.name}</option>`).join('');$('hi').value=String(S.hi);
  $('minC').value=S.minC;$('drop').checked=S.drop;
  $('metric').onchange=e=>{S.metric=e.target.value;render()};
  $('win').onchange=e=>{S.win=e.target.value==='all'?'all':Number(e.target.value);render()};
  $('sort').onchange=e=>{S.sort=e.target.value;render()};
  $('hi').onchange=e=>{S.hi=e.target.value;render()};
  $('minC').onchange=e=>{S.minC=Math.max(1,Number(e.target.value)||1);render()};
  $('drop').onchange=e=>{S.drop=e.target.checked;render()};
  const c=$('chart');
  c.addEventListener('mousemove',e=>{const h=e.target.closest&&e.target.closest('.hit');if(h)tipFor(h,e);else $('tip').style.display='none'});
  c.addEventListener('mouseleave',()=>{$('tip').style.display='none'});
  render()}
if(typeof document!=='undefined'&&document.getElementById)init();
</script></body></html>"""
payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(HTML.replace("__DATA__", payload), encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")
