'use strict';
const $=s=>document.querySelector(s), content=$('#content'), red='#e44538', green='#10836b', blue='#4862be'
const paths={
 overview:'M3 3h7v8H3zM14 3h7v5h-7zM3 15h7v6H3zM14 12h7v9h-7z',
 restaurant:'M4 12v9h16v-9M4 3h16l2 6a3.3 3.3 0 0 1-6.6 0 3.4 3.4 0 0 1-6.8 0A3.3 3.3 0 0 1 2 9zM9 21v-6h6v6',
 study:'M3 20V4M3 20h18M6 15l5-5 4 3 6-8M17 5h4v4',
 incident:'M2 12h5l3-9 4 18 3-9h5',
 analyst:'M11 3c-1 7-2 8-9 9 7 1 8 2 9 9 1-7 2-8 9-9-7-1-8-2-9-9ZM19 2v6m-3-3h6',
 monitor:'M3 6h7m4 0h7M3 12h12m4 0h2M3 18h3m4 0h11M10 4h4v4h-4zM15 10h4v4h-4zM6 16h4v4H6z',
 answers:'M3 4h18v16H3zM3 9h18M9 9v11M3 14h18',pdf:'M5 2h9l5 5v15H5zM14 2v6h5M8 12h8m-8 5h5',
 source:'m7 7-5 5 5 5m10-10 5 5-5 5M14 3l-4 18', arrow:'M3 12h17m-6-6 6 6-6 6',
 money:'M5 4h14M5 9h14M6 4h4a5 5 0 0 1 0 10H6l9 7',
 click:'M4 3l6 17 3-7 7-3ZM14 14l6 6', bag:'M4 7h16l1 14H3zM8 10V6a4 4 0 1 1 8 0v4',
 percent:'M4 20 20 4M6 4a3 3 0 1 1 0 6 3 3 0 1 1 0-6M18 14a3 3 0 1 1 0 6 3 3 0 1 1 0-6',
 warning:'M12 3 2 21h20zM12 9v5m0 3v.5'}
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24" class="icon"><path d="${paths[k]}"/></svg>`
const pages={overview:'Ads overview',restaurant:'Restaurant view',study:'Incrementality',incident:'Week 21 review',monitor:'Planning & alerts',analyst:'AI analyst',answers:'15 answers'}
const nav=$('#nav')
nav.innerHTML=Object.entries(pages).map(([id,label],i)=>
  (['Workspace','','Research','','','Tools',''][i]?`<label>${['Workspace','','Research','','','Tools',''][i]}</label>`:'')+
  `<a href="#${id}" id="n-${id}">${icon(id)}${label}</a>`).join('')
for(const id of ['pdf','source','askLink']) $('#'+id).insertAdjacentHTML('afterbegin',icon(id=='askLink'?'analyst':id))
let catalog,data,page,city='',first=1,last=26,store='RCHE093',metric='gmv',sort='gmv',epoch=0
const names={gmv:'Delivered GMV',attempts:'Order attempts',orders:'Delivered orders',spend:'Ad spend',roas:'Attributed ROAS',revenue:'Attributed GMV',clicks:'Ad clicks',ctr:'Click-through rate',conversion:'Click conversion',aov:'Average order value',attributed_orders:'Attributed orders',impressions:'Impressions',cpc:'Cost per click',failure_rate:'Payment failure rate'}
const escapeText=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const num=(v,d=0)=>Number(v).toLocaleString('en-IN',{maximumFractionDigits:d,minimumFractionDigits:d})
function fmt(v,k='',short=false){
 if(v==null)return '—'
 if(['ctr','conversion','failure_rate','pct'].includes(k))return num(100*v,2)+'%'
 if(k==='roas')return num(v,2)+'×'
 const rupee=['gmv','spend','aov','revenue','cpc','inr'].includes(k)
 const sign=v<0?'−':'';v=Math.abs(v)
 const scale=short?(v>=1e7?1e7:v>=1e5?1e5:v>=1e4?1e3:1):1
 return sign+(rupee?'₹':'')+num(v/scale,scale>1?2:rupee&&v%1?2:0)+({1:'',1000:'K',100000:'L',10000000:'Cr'}[scale])
}
const date=(w,end=false)=>new Date(Date.UTC(2026,3,6+7*(w-1)+(end?6:0))).toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'})
const period=()=>date(first)+' – '+date(last,true)
const option=(v,t,selected)=>`<option value="${v}" ${selected?'selected':''}>${escapeText(t)}</option>`
const opts=(arr,v)=>arr.map(x=>option(x,names[x]||x,x===v)).join('')
const head=(title,sub,tools='')=>`<header><div><h1>${title}</h1><p>${sub}</p></div>${tools}</header>`
const title=(t,s='',action='')=>`<div class="headline"><div><h2>${t}</h2>${s?`<p>${s}</p>`:''}</div>${action}</div>`
const link=(id,t)=>`<a class="link" href="#${id}">${t} ${icon('arrow')}</a>`
const dot=(color,t)=>`<span><i class="dot" style="background:${color}"></i>${t}</span>`
const bar=(name,amount,pct,col=red)=>`<div class="bar"><div class="row"><span>${escapeText(name)}</span><strong>${amount}</strong></div><div class="track"><i style="width:${Math.min(100,Math.max(0,pct))}%;background:${col}"></i></div></div>`
const table=(cols,rows)=>`<div class="scroll"><table><thead><tr>${cols.map(x=>'<th>'+x+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
async function get(path,opts){
 const res=await fetch(path,opts)
 if(!res.ok)throw Error('Request failed. Please refresh and try again.')
 return res.json()
}
function spark(vals,c){
 const max=Math.max(...vals),min=Math.min(...vals)
 const pts=vals.map((v,i)=>[i*85/(vals.length-1||1),24-20*(v-min)/(max-min||1)].join(',')).join(' ')
 return `<svg class="spark" viewBox="0 0 85 28" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,28 ${pts} 85,28" fill="${c}" opacity=".08"/><polyline points="${pts}" fill="none" stroke="${c}" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6"/></svg>`
}
function card(k,caption,ico,c){
 const v=data.total[k],series=data.weeks.map(w=>w[k]).filter(x=>x!=null)
 return `<article class="box metric"><div class="row">${names[k]}${icon(ico)}</div><div class="num" title="${fmt(v,k)}">${fmt(v,k,true)}</div><div class="row"><small>${caption}</small>${series.length>1?spark(series,c):''}</div></article>`
}
let redraw=null
function chart(host,series,labels,k,cut){
 const width=Math.max(220,host.clientWidth),height=width<440?202:235
 const left=width<440?58:68,w=width-left-14,h=height-47
 const values=series.flatMap(s=>s.y.filter(v=>v!=null))
 if(!values.length){host.onpointermove=host.onpointerleave=null;host.innerHTML='<p>No eligible activity for this metric in the selected weeks.</p>';return}
 const lo=Math.min(...values),hi=Math.max(...values),pad=(hi-lo)*.14||hi*.1||1
 const min=Math.max(0,lo-pad),max=hi+pad,n=labels.length
 const x=i=>left+(n>1?i/(n-1):.5)*w,y=v=>16+h*(max-v)/(max-min||1)
 let base=''
 for(let j=0;j<=4;j++){
  let v=min+(max-min)*j/4
  base+=`<path d="M${left} ${y(v)}h${w}" stroke="#e5e9ef" stroke-dasharray="3 4"/><text x="${left-9}" y="${y(v)+4}" text-anchor="end">${fmt(v,k,true)}</text>`
 }
 const steps=Math.max(2,Math.floor(w/68))
 for(let i=0;i<n;i+=Math.max(1,Math.ceil((n-1)/steps)))base+=`<text text-anchor="middle" x="${x(i)}" y="${height-6}">${labels[i].split(' –')[0]}</text>`
 if(cut!=null)base+=`<rect x="${x(cut)}" y="15" width="${left+w-x(cut)}" height="${h}" fill="#eaf5f1" opacity=".7"/><path d="M${x(cut)} 15v${h}" stroke="${green}" stroke-dasharray="4 3"/>`
 for(let s of series){
  const points=s.y.map((v,i)=>v==null?null:[x(i),y(v)]).filter(Boolean)
  if(!points.length)continue
  const str=points.map(p=>p.join(',')).join(' ')
  if(series.length===1)base+=`<defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="${s.c}" stop-opacity=".17"/><stop offset="1" stop-color="${s.c}" stop-opacity=".01"/></linearGradient></defs><polygon points="${points[0][0]},${16+h} ${str} ${points.at(-1)[0]},${16+h}" fill="url(#fill)"/>`
  base+=`<polyline fill="none" stroke="${s.c}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" points="${str}"/>`
  base+=points.map(([a,b],i)=>`<circle cx="${a}" cy="${b}" r="${i===points.length-1?4:2.4}" stroke="white" stroke-width="1" fill="${s.c}"/>`).join('')
 }
 host.innerHTML=`<svg role="img" aria-label="${series.map(s=>s.name).join(' and ')} by week" viewBox="0 0 ${width} ${height}">${base}<line id="hair" y1="14" y2="${16+h}" visibility="hidden" stroke="#69798b" stroke-dasharray="3 2"/></svg>`
 host.onpointermove=e=>{
  const i=Math.min(n-1,Math.max(0,Math.round((e.clientX-host.getBoundingClientRect().left-left)/w*(n-1))))
  $('#tip').hidden=false;$('#tip').textContent=labels[i]+'\n'+series.map(s=>s.name+'  '+fmt(s.y[i],k)).join('\n')
  Object.assign($('#tip').style,{left:Math.max(4,Math.min(innerWidth-225,e.clientX+12))+'px',top:Math.max(5,e.clientY-92)+'px'})
  const line=host.querySelector('#hair');line.setAttribute('x1',x(i));line.setAttribute('x2',x(i));line.setAttribute('visibility','visible')
 }
 host.onpointerleave=()=>{$('#tip').hidden=true;host.querySelector('#hair')?.setAttribute('visibility','hidden')}
}
function filters(isStore){
 const span=first===1&&last===26?'all':first+'-'+last
 const scopes=isStore?`<select id="stores" aria-label="Restaurant">${catalog.stores.map(s=>option(s.restaurant_id,s.name+' · '+s.restaurant_id,s.restaurant_id===store)).join('')}</select>`:`<select id="cities" aria-label="Market">${option('','All cities',!city)+opts(catalog.cities,city)}</select>`
 const spans=[['all','Full period'],['1-8','Pre-launch'],['9-16','Early rollout'],['17-26','Both cohorts'],['20-21','Weeks 20–21'],['21-21','Week 21'],['23-26','Last 4 weeks']]
 return `<div class="controls">${scopes}<select id="span" aria-label="Date range">${spans.map(([v,t])=>option(v,t,span===v)).join('')}</select></div>`
}
function compare(){
 const r=catalog.study.rollout
 return `<section class="box">${title('Did Boost create sales?','Four early cities · 1 Jun – 26 Jul')}
 ${bar('Attributed ROAS',fmt(r.naive,'roas'),100,'#485871')}${bar('Incremental ROAS',fmt(r.iroas[0],'roas'),r.iroas[0]/r.naive*100,green)}
 <div class="note"><strong>95% interval &nbsp; −0.33× to 1.30×</strong><p>The estimate includes zero. Test with a holdout before increasing bids.</p></div>${link('study','Explore the evidence')}</section>`
}
function storeInfo(){
 const s=catalog.stores.find(x=>x.restaurant_id===store),c=data.campaign,t=data.total
 return `<section class="box">${title(s.name,s.city+' · '+s.cuisine+' · ★ '+s.rating)}
 ${c?`<p>Campaign ${c.campaign_id} · ${c.objective}</p><hr><div class="row">Daily budget <b>${fmt(c.daily_budget_inr,'inr')}</b></div><div class="row">Average click cost <b>${fmt(t.cpc,'inr')}</b></div><div class="row">Bid per click <b>${fmt(c.cpc_bid_inr,'inr')}</b></div>
 <div class="note">Scheduled ${c.start_date} to ${c.end_date}. ${!t.clicks?'No paid clicks in this selection.':'Check your margins before raising the bid. Click attribution cannot establish your incremental profit.'}</div>`:'<p>This restaurant did not run a Boost campaign in this period. Paid returns are unavailable.</p>'}</section>`
}
function breakdown(){
 const col=city?'cuisine':'city',keys=['gmv','orders','spend','ctr','conversion','roas']
 const rows=[...data.breakdown].sort((a,b)=>(b[sort]??-1)-(a[sort]??-1))
 $('#leader').innerHTML=title(city?'Cuisine performance':'Market performance',period()+' · Select a column to rank results')+
 table([city?'Cuisine':'City',...keys.map(k=>`<button data-sort="${k}">${k==='ctr'?'CTR':k==='conversion'?'Conversion':names[k]}${k===sort?' ↓':''}</button>`)],rows.map(r=>[city?r[col]:`<button data-city="${r.city}">${r.city}</button>`,...keys.map(k=>fmt(r[k],k))]))+
 '<p class="table-footer">Delivered item value in INR. ROAS credits the last qualifying click within 24 hours. A dash indicates no eligible denominator.</p>'
 document.querySelectorAll('[data-sort]').forEach(b=>b.onclick=()=>{sort=b.dataset.sort;breakdown()})
 document.querySelectorAll('[data-city]').forEach(b=>b.onclick=()=>{city=b.dataset.city;route()})
}
async function dashboard(isStore,seq){
 const params=new URLSearchParams({city:isStore?'':city,store:isStore?store:'',first,last})
 const snapshot=await get('/api/dashboard?'+params)
 if(seq!==epoch)return
 data=snapshot
 const t=data.total
 const cards=isStore?[['gmv',num(t.orders)+' delivered','money',red],['spend',num(t.clicks)+' clicks','click',blue],['revenue',num(t.attributed_orders)+' orders','bag',green],['roas','24h attribution','study',red]]:
 [['gmv',num(t.orders)+' orders','money',red],['spend',num(t.advertisers)+' advertisers','bag',blue],['ctr',fmt(t.clicks,'',true)+' clicks','click',green],['roas','24h attribution','study',red]]
 const keys=['gmv','orders','spend','ctr','roas','conversion','revenue','failure_rate','aov','clicks','impressions']
 content.innerHTML=head(pages[page],period()+' 2026 · '+(isStore?'Restaurant performance':city||'All 9 cities'),filters(isStore))+
 `<div class="cards">${cards.map(a=>card(...a)).join('')}</div><div class="panels"><section class="box">
 ${title('Weekly performance','Weeks '+first+'–'+last+' · 2026','<select id="measure" aria-label="Trend metric">'+opts(keys,metric)+'</select>')}
 <div id="trend" class="chart"></div><div class="legend" id="legend"></div></section>${isStore?storeInfo():compare()}</div>`+
 (isStore?`<section class="box">${title('Weekly statement','Orders are reported by delivery status. Paid credit follows click date.')}${table(['Week','GMV','Spend','Clicks','CTR','Attributed orders','ROAS'],data.weeks.map(w=>['W'+w.week+' · '+date(w.week),...['gmv','spend','clicks','ctr','attributed_orders','roas'].map(k=>fmt(w[k],k))]))}</section>`:
 `${(!city||city==='Kolkata')&&first<=21&&last>=21?`<div class="alert">${icon('warning')}<div><strong>Kolkata lost 20.9% of GMV in week 21</strong><p>Payment failures rose sharply on Android 7.4.0 with UPI.</p></div>${link('incident','Review incident')}</div>`:''}<section id="leader" class="box"></section>`)
 if(!isStore)breakdown()
 redraw=()=>{
  chart($('#trend'),[{name:names[metric],y:data.weeks.map(w=>w[metric]),c:red}],data.weeks.map(w=>date(w.week)+' – '+date(w.week,true)+' · W'+w.week),metric)
  $('#legend').innerHTML=dot(red,names[metric])+'<span>·</span> '+fmt(t[metric],metric)+' for this period'+(metric==='roas'&&first<=8?'<span>Week 8 has very little pre-launch spend.</span>':'')
 }
 redraw()
 $('#measure').onchange=e=>{metric=e.target.value;redraw()}
 $('#span').onchange=e=>{[first,last]=e.target.value==='all'?[1,26]:e.target.value.split('-').map(Number);route()}
 if(isStore)$('#stores').onchange=e=>{store=e.target.value;route()}
 else $('#cities').onchange=e=>{city=e.target.value;route()}
}
function study(){
 const r=catalog.study.rollout,o=r.orders
 content.innerHTML=head('Did Boost create demand?','Difference-in-differences · 4 early and 5 later markets')+
 `<div class="panels"><section class="box">${title('Weekly average per city','Shading marks the early launch on 1 June','<select id="outcome" aria-label="Study outcome">'+opts(['orders','gmv'],'orders')+'</select>')}
 <div id="cohorts" class="chart"></div><div class="legend">${dot(green,'Early launch')}${dot(blue,'Later launch')}</div></section>${compare()}</div>
 <div class="pair"><section class="box">${title('Eight weeks of early availability','1 June – 26 July · 32 treated city-weeks')}
 ${table(['Measure','Estimate','95% interval'],[['Extra orders','1,891','−290 to 4,072'],['Extra GMV','₹9.22L','−₹6.34L to ₹24.78L'],['Ad spend','₹19.06L','Observed']])}
 <p class="detail">The estimate measures the effect of offering ads across an entire city. It includes any orders shifted between restaurants. We cannot infer an individual restaurant’s lift.</p></section>
 <section class="box">${title('How sensitive is attribution?','Same restaurant and customer · all six months')}
 ${r.windows.map(([h,n,v])=>bar(h+' hours · '+num(n)+' orders',fmt(v,'roas'),v/4*100,h===24?red:'#8394af')).join('')}</section></div>
 <section class="box">${title('Why the comparison is credible, and where it can fail')}
 <h3>Comparison group</h3><p class="detail">Bengaluru, Chennai, Hyderabad and Pune launched on 1 June. The five other markets stayed untreated until 27 July. We compare changes in average weekly orders from weeks 1–8 to 9–16. The early group gained ${num((o.early.slice(8).reduce((a,b)=>a+b)-o.early.slice(0,8).reduce((a,b)=>a+b))/8,1)} orders per city-week. The comparison group gained ${num((o.late.slice(8).reduce((a,b)=>a+b)-o.late.slice(0,8).reduce((a,b)=>a+b))/8,1)}. The difference is ${num(o.per_week[0],1)}.</p>
 <hr><h3>Pre-launch checks</h3><p class="detail">The slope gap before launch was 1.48 orders per week (95% interval −12.78 to 15.73). A false launch at week 5 gives +13.1 orders per city-week (−76.4 to 102.7). Neither test rules out meaningful trend differences.</p>
 <hr><h3>Uncertainty</h3><p class="detail">Welch intervals use nine independent city changes. Leaving one city out gives +44.1 to +78.4 orders. Dropping the weeks immediately before each launch gives +54.1. Local promotions, festivals or spillovers could bias the effect. Randomise a holdout before scaling.</p></section>`
 document.querySelector('a[href="#study"].link')?.remove()
 redraw=()=>{
  const k=$('#outcome').value
  chart($('#cohorts'),[{name:'Early',y:r[k].early,c:green},{name:'Later',y:r[k].late,c:blue}],r.orders.early.map((_,i)=>'W'+(i+1)),k,7.5)
 }
 $('#outcome').onchange=redraw;redraw()
}
function incident(){
 const a=catalog.study.incident
 content.innerHTML=head('Kolkata checkout incident','24–30 August 2026 · Week 21 vs week 20')+
 `<section class="box block focus">${title('₹3,96,176 less GMV in a week','Kolkata fell 20.91% while nationwide GMV rose 0.67%.')}
 ${table(['Kolkata','Sessions','Conversion','AOV','Delivered','GMV','Failures'],a.rows.map(([s,c,v,n,g,t,f],i)=>['W'+(20+i),num(s),fmt(c,'pct'),fmt(v,'aov'),num(n),fmt(g,'gmv'),fmt(f/t,'pct')]))}</section>
 <div class="pair"><section class="box">${title('What moved GMV?','Contribution to the observed decline')}
 ${a.bridge.map((v,i)=>bar(['Sessions','Deliveries per session','Order value'][i],fmt(Math.round(v),'gmv'),-v/396176*100,i===1?red:'#77879c')).join('')}
 <p class="detail">Conversion accounts for 84.4% of the decline. We averaged the effects of replacing traffic, conversion and basket size in all six possible orders.</p></section>
 <section class="box">${title('Android UPI failures','Kolkata · failed payments as a share of attempts')}
 ${a.groups.map(([w,v,n,f])=>bar('W'+w+' · v'+v+' · '+f+'/'+n,fmt(f/n,'pct'),f/n*100,v==='7.4.0'?red:green)).join('')}</section></div>
 <section class="box">${title('Isolate the payment path')}
 <p>Version 7.4.0 recorded 606 failures in 940 UPI attempts on 24–29 August. Other Android builds in Kolkata were much less affected. On 30 August version 7.4.1 recorded 5 failures in 260 attempts. The data isolates the failure path but cannot identify a specific code defect.</p>
 <div class="note"><strong>Estimated impact · ${num(a.excess)} excess failures, ${num(a.saved)} lost deliveries, ${fmt(Math.round(a.loss),'gmv')} in missed GMV</strong><p>Apply the week 20 Android UPI failure and post-payment completion rates to the affected attempts. Value recovered deliveries at the average failed basket. This scenario accounts for ${fmt(a.share,'pct')} of the decline. Retries may reduce actual losses.</p></div>
 <p class="detail">Daily rainfall rose from 13.0 to 34.4 mm. Sessions fell only 1.4%. Investigate gateway logs by build and method, roll back affected traffic and gate future releases on UPI success.</p></section>`
}
async function monitor(){
 const {forecast:f,alerts}=catalog.study
 content.innerHTML=head('Planning & alerts','Use the historical signals to design the next test.')+
 `<div class="panels"><section class="box">${title('Budget allocation scenario','All nine markets · weeks 17–26')}
 <label class="row" for="cap">Maximum change per city <strong id="capValue">5%</strong></label><input type="range" min="0" max="15" value="5" id="cap">
 <div id="allocation"></div><p class="detail">The model shifts spend from lower to higher observed ROAS while keeping total spend fixed. It assumes constant returns. Treat the output as a holdout test proposal, since marginal lift is unknown.</p></section>
 <div><section class="box block">${title('National GMV forecast','5–11 October · week 27')}<div class="num">${fmt(f.point,'gmv',true)}</div>
 <p>Range ${fmt(f.low,'gmv',true)} – ${fmt(f.high,'gmv',true)}</p><p class="detail">Trailing four-week mean. The error band targets 90% using weeks 5–18. It covered 6 of 8 backtest weeks, with ${fmt(f.mae,'gmv',true)} mean absolute error.</p></section>
 <section class="box">${title('Anomaly alerts','Three standard deviations from the prior six weeks')}
 ${alerts.map(a=>`<div class="row"><strong>${a.city} · W${a.week}</strong><span class="red">${fmt(a.actual,a.metric==='GMV'?'gmv':'pct',true)}</span></div><small>${a.metric} · baseline ${fmt(a.baseline,a.metric==='GMV'?'gmv':'pct',true)}</small><hr>`).join('')}</section></div></div>`
 const plan=async()=>{
  const v=$('#cap').value;$('#capValue').textContent=v+'%'
  const p=await get('/api/plan?cap='+v)
  if($('#cap')?.value!==v)return
  $('#allocation').innerHTML=`<p class="block">Shift <b>${fmt(p.shift,'inr')}</b> · modelled attributed GMV change <b class="green">+${fmt(p.difference,'inr')}</b></p>`+
   table(['Market','ROAS','Shift','New budget'],p.rows.map(r=>[r.city,fmt(r.roas,'roas'),`<span class="${r.delta>=0?'green':'red'}">${r.delta>0?'+':''}${fmt(Math.round(r.delta),'inr')}</span>`,fmt(Math.round(r.delta+r.spend),'inr')]))
 }
 $('#cap').oninput=plan;await plan()
}
function analyst(){
 const samples=['Which city has the highest CTR?','GMV in Bangalore by month','Which cuisine converts best?','What is incremental ROAS?','Payment failure rate in Calcutta in week 21 by platform']
 content.innerHTML=head('Ask the analyst','Ask about sales, advertising, the rollout or checkout performance.','<span class="tag">Read-only SQL</span>')+
 `<section class="box"><form id="qa" class="question"><input id="prompt" aria-label="Your question" maxlength="400" required placeholder="How much did advertisers spend in Pune?"><button class="primary">Ask ${icon('arrow')}</button></form>
 <div class="controls">${samples.map(q=>`<button class="suggest">${q}</button>`).join('')}</div>
 <p class="detail">The analyst uses the complete dataset. Specify city, restaurant ID, week or month in your question. Bangalore and Bengaluru refer to the same market.</p></section>
 <div id="result"></div>
 <details class="box"><summary>Metric definitions and scope</summary><p class="detail">GMV counts delivered item value before discounts and excludes delivery fees. CTR uses served impressions. Click conversion counts distinct converting clicks. The last click at the same restaurant by the same customer can receive credit for deliveries within 24 hours. All dates use IST. Week 1 starts 6 April. Rollout estimates cover weeks 9–16 only.</p></details>`
 const form=$('#qa')
 document.querySelectorAll('.suggest').forEach(b=>b.onclick=()=>{$('#prompt').value=b.textContent;form.requestSubmit()})
 let id=0
 form.onsubmit=async e=>{
  e.preventDefault()
  let n=++id
  const question=$('#prompt').value,output=$('#result')
  output.innerHTML='<p>Checking the metric and running SQL…</p>'
  try{
   const a=await get('/api/explore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})})
   if(n!==id)return
   const mx=Math.max(1e-9,...a.chart.map(x=>Math.abs(x.value)))
   const units=({multiple:'roas',pct:'pct',inr:'inr',count:'count'})[a.unit]||(/rate|conversion|cancelled .+%|share|of spend/.test(a.answer.toLowerCase())?'pct':a.answer.includes('₹')?'inr':a.answer.includes('×')?'roas':'')
   output.innerHTML=`<section class="box block"><small>${escapeText(question)}</small><h2 style="margin:10px 0 20px">${escapeText(a.answer)}</h2>
    ${a.chart.slice(0,30).map(r=>bar(r.label,fmt(r.value,units),Math.abs(r.value)/mx*100,r.value<0?red:green)).join('')}
    ${a.chart.length>30?'<p>Showing the first 30 results.</p>':''}
    ${a.sql?'<details><summary>SQL executed</summary><pre>'+escapeText(a.sql)+'</pre></details>':''}</section>`
  }catch(err){output.textContent=err.message}
 }
}
function answers(){
 content.innerHTML=head('Business questions','15 answers · full export · click a question for the DuckDB query','<a class="btn primary" href="/answers.csv">Download CSV ↓</a>')+
 catalog.answers.map(a=>`<details class="box"><summary>${String(a.id).padStart(2,'0')} &nbsp; ${escapeText(a.question)}</summary>
 ${Object.entries(a.result).map(([k,v])=>`<div class="row" style="margin:10px 0"><span>${k.replaceAll('_',' ')}</span><b>${typeof v==='number'?(['ctr','conversion','relative','change','cancellation_rate','payment_failure_rate','share'].includes(k)?fmt(v,'pct'):num(v,Number.isInteger(v)?0:4)):escapeText(v)}</b></div>`).join('')}<pre>${escapeText(a.sql)}</pre></details>`).join('')
}
async function route(){
 const seq=++epoch
 page=Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):'overview'
 redraw=null;$('#tip').hidden=true
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.id==='n-'+page))
 $('#crumb').innerHTML='Boost &nbsp; / &nbsp; <b>'+pages[page]+'</b>'
 window.scrollTo(0,0)
 try{
  if(!catalog)catalog=await get('/api/catalog')
  if(epoch!==seq)return
  if(['overview','restaurant'].includes(page))await dashboard(page==='restaurant',seq)
  else await ({study,incident,monitor,analyst,answers})[page]()
 }catch(err){content.textContent='Unable to display this view. '+err.message;console.error(err)}
}
window.addEventListener('hashchange',route)
window.addEventListener('resize',()=>redraw?.())
route()
