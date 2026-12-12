import {compare,faults,modes,report,suite} from './evaluate.mjs'
import {otlp} from './trace.mjs'
const $ = id=>document.getElementById(id)
const paths={
  git:'M6 4v11a4 4 0 0 0 4 4h6M6 12q12 0 12-6M3 4a3 3 0 1 0 6 0a3 3 0 0 0-6 0M15 4a3 3 0 1 0 6 0a3 3 0 0 0-6 0M15 19a3 3 0 1 0 6 0a3 3 0 0 0-6 0',
  download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  play:'M6 4v16l13-8Z',arrow:'M3 12h18m-7-7 7 7-7 7',
  bolt:'m14 2-11 12h8l-1 8 11-13h-8Z',
  check:'M8 12l3 3 5-6M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
  shield:'M12 2 4 5v6q0 7 8 11 8-4 8-11V5zM9 12l2 2 4-5',
  clock:'M12 6v6l4 2M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
  pulse:'M2 12h5l3-8 4 16 3-8h5'
}
const icon=name=>'<svg width="17" height="17" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="'+paths[name]+'"/></svg>'
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon))
const word=s=>({email_followup:'Email follow-up',callback_15min:'15-minute callback',tool_sink:'Test tools'})[s]||
  s.replaceAll('_',' ').replace(/^./,c=>c.toUpperCase())
function detail(event){
  if(event.name==='tool.executed')return event.detail.includes('create_ticket')?'Recorded a simulated ticket.':'Recorded a simulated email.'
  if(event.name==='plan.ready'&&mode==='guarded')return 'Sent the approved actions to the test tools.'
  return event.detail.replace('Proposed consent_contact','Proposed contact permission').replace('Proposed impact_level','Proposed impact level')
}
const format=a=>a.map(s=>({create_ticket:'Ticket',email_summary:'Email'})[s]).join(' + ')||'No action'
const ratio=r=>+(100*r.pass/r.n).toFixed(1)+'%'
const title=m=>m==='guarded'?'Guarded':'Baseline'
const get=async name=>{
  const response=await fetch('lab/'+name+'.json')
  if(!response.ok) throw Error(name+' unavailable')
  return response.json()
}
const download=(name,data)=>{
  const href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  const a=document.createElement('a')
  a.download=name+'.json'; a.href=href; a.click()
  setTimeout(()=>URL.revokeObjectURL(href),10000)
}
const conditions=Object.keys(faults)
let cases,labels,pairs,stats,pair,view='compare',mode='guarded'
const colors={won:'Recovered',both:'Both pass',held:'Deferred',failed:'Failed',pass:'Passed',review:'Review',lost:'Regressed'}
function color(p){
  if(view==='compare'){
    if(p.guarded.pass)return p.baseline.pass?'both':'won'
    if(p.baseline.pass)return 'lost'
    return p.guarded.outcome==='deferred'?'held':'failed'
  }
  const r=p[view]
  return r.outcome==='deferred'?'held':r.outcome==='triaged'?'review':r.pass?'pass':'failed'
}
function metrics(){
  const {baseline:b,guarded:g}=stats.total
  const item=(symbol,label,from,to,note)=>'<div class="metric"><h3>'+icon(symbol)+label+
    '</h3><div class="values">'+from+icon('arrow')+'<strong>'+to+'</strong></div><small>'+note+'</small></div>'
  $('metrics').innerHTML=item('check','Pass rate',ratio(b),ratio(g),g.resolved+' completed · '+g.triaged+' correct reviews')+
    item('shield','Extra actions',b.excess,g.excess,'Unapproved or duplicate effects')+
    item('clock','P95 latency',b.p95,g.p95+'<em> ms</em>','Simulated time per task')+
    item('pulse','Model calls',b.calls,g.calls,'Planner and reviewer attempts')
  $('status').innerHTML='<span>Baseline '+icon('arrow')+' <b>Guarded</b></span> <span>400 paired tests · 40 cases × 10 conditions</span>'
  cost()
}
function cost(){
  const [a,b]=[$('in-rate'),$('out-rate')]
  if(![a,b].every(x=>x.value!==''&&x.validity.valid)){$('cost').textContent='Enter two prices from 0 to 10,000.';return}
  $('cost').textContent=modes.map(m=>{
    const t=stats.total[m]
    return title(m)+' $'+((a.value*t.inputTokens+b.value*t.outputTokens)/1e6).toFixed(4)
  }).join(' · ')+' per suite'
}
function matrix(){
  for(const button of $('views').children)button.setAttribute('aria-pressed',button.dataset.view===view)
  const key=kind=>'<span><i class="'+kind+'"></i>'+colors[kind]+'</span>'
  const present=new Set(pairs.map(color))
  $('legend').innerHTML=Object.keys(colors).filter(k=>present.has(k)).map(key).join('')
  $('matrix').innerHTML='<div class="axis"><span>Condition</span><div><span>01</span><span>10</span><span>20</span><span>30</span><span>40</span></div><span>'+(view==='compare'?'Fixed':'Pass')+'</span></div>'+
    conditions.map((f,i)=>{
      const group=pairs.slice(i*cases.length,(i+1)*cases.length)
      const count=view==='compare'?group.filter(p=>p.guarded.pass&&!p.baseline.pass).length:stats.conditions[f][view].pass
      return '<div class="row" data-fault="'+f+'"><button class="row-name">'+faults[f][0]+'</button><div class="cells">'+group.map((p,j)=>{
        const label=faults[f][0]+' · '+p.input.id+' · '+colors[color(p)]
        return '<button tabindex="-1" aria-label="'+label+'" data-idx="'+(i*cases.length+j)+'" class="cell '+color(p)+'"></button>'
      }).join('')+'</div><b>'+count+'</b></div>'
    }).join('')
  mark()
}
function mark(){
  const old=$('matrix').querySelector('.chosen')
  if(old){old.classList.remove('chosen');old.tabIndex=-1;old.closest('.row').classList.remove('current')}
  const i=conditions.indexOf($('fault').value)*cases.length+$('case').selectedIndex
  const cell=$('matrix').querySelector('[data-idx="'+i+'"]')
  cell.classList.add('chosen');cell.tabIndex=0;cell.closest('.row').classList.add('current')
}
function select(idx,focus=false){
  const p=pairs[idx]
  if(!p)return
  $('case').value=p.input.id;$('fault').value=p.input.fault
  refresh()
  if(focus)$('matrix').querySelector('.chosen').focus()
}
function hint(el){
  if(!el?.matches('.cell')){$('hint').hidden=true;return}
  const box=el.getBoundingClientRect(),target=$('hint')
  target.hidden=false;target.textContent=el.getAttribute('aria-label')
  target.style.left=Math.max(6,Math.min(innerWidth-target.offsetWidth-6,box.left-target.offsetWidth/2))+'px'
  target.style.top=box.top>48?box.top-38+'px':box.bottom+6+'px'
}
function describe(r){
  if(r.outcome==='deferred')return 'Deferred'
  if(r.outcome==='triaged')return 'Correct review'
  if(r.pass)return 'Passed'
  if(r.invented.length)return 'Invented fact'
  if(r.excess.length)return new Set(r.actions).size<r.actions.length?'Duplicate':'Extra action'
  return 'Failed'
}
function refresh(){
  const f=$('fault').value,c=cases[$('case').selectedIndex]
  pair=compare(c,f,labels)
  const v=c.coverage
  $('case-info').innerHTML='<div>'+word(v.primary_issue)+' · '+word(v.impact_level)+' impact · NPS '+v.nps_score+'</div><p>“'+pair.input.message+'”</p>'+
    '<small>Consent '+(v.consent_contact?'given':'denied')+' · '+(v.contact_email?'Address on file':'No address')+'</small>'
  $('preview').innerHTML=modes.map(m=>'<div>'+title(m)+'<b class="'+pair[m].outcome+'">'+describe(pair[m])+'</b></div>').join('')
  const change=pair.baseline.invented[0]
  const story=change==='consent_contact'?'The planner invented consent. The guarded agent checked the evidence and blocked the email.':
    change==='impact_level'?'The planner changed the impact level. The guarded agent restored the customer’s original rating.':
    pair.guarded.deduplicated?'A lost receipt triggered a retry. The guarded agent reused the first receipt to prevent a duplicate.':faults[f][1]
  $('trace-note').textContent=faults[f][0]+' / '+c.id+' · '+story
  const url=new URL(location.href)
  url.searchParams.set('fault',f);url.searchParams.set('case',c.id)
  if(url.search!==location.search)history.replaceState(null,'',url)
  mark();trace()
}
function trace(){
  const run=pair[mode],c=pair.input.coverage
  $('comparison').innerHTML=modes.map(m=>'<button data-mode="'+m+'" aria-pressed="'+(m===mode)+'">'+
    '<strong>'+title(m)+'</strong><b class="'+pair[m].outcome+'">'+describe(pair[m])+'</b><span>'+pair[m].elapsedMs+' ms · '+pair[m].calls+(pair[m].calls===1?' call':' calls')+'</span></button>').join('')
  const expected=pair.input.fault==='conflict'?'Review':format(pair.expected)
  const consent=pair.input.fault==='conflict'?'Conflicting':c.consent_contact?'Given':'Denied'
  $('decision').innerHTML='<span>Preference <b>'+word(c.resolution_pref)+'</b></span><span>Consent <b>'+consent+'</b></span><span>Expected <b>'+expected+'</b></span><span>Executed <b>'+format(run.actions)+'</b></span><span>Tokens <b>'+run.inputTokens+' in / '+run.outputTokens+' out</b></span>'
  $('events').innerHTML=run.events.map(e=>'<div class="event '+e.status+'"><div><i></i>'+word(e.agent)+'</div><div>'+detail(e)+'</div><div class="track"><i style="left:'+100*e.startMs/run.elapsedMs+'%;width:'+100*e.durationMs/run.elapsedMs+'%"></i></div><code>'+e.durationMs+' ms</code></div>').join('')
}
function study(data){
  $('scores').innerHTML=[['Model proposals',data.model],['Python action policy',data.service]].map(([label,n])=>
    '<div>'+label+'<strong>'+n+' / '+data.total+'</strong></div><div class="bar"><i style="width:'+100*n/data.total+'%"></i></div>').join('')
  const misses=data.cases.filter(r=>r.expected.includes('email_summary')&&!r.proposal.includes('email_summary')).length
  $('study-result').textContent='The model missed '+misses+' requested email summaries. The service recalculated actions from the facts. This test isolates tool selection and assumes accurate input fields.'
  $('model-table').innerHTML='<table><thead><tr><th>Case</th><th>Expected</th><th>Model</th><th>Service</th></tr></thead><tbody>'+data.cases.map(r=>'<tr><td>'+r.id+'</td><td>'+format(r.expected)+'</td><td>'+format(r.proposal)+'</td><td>'+format(r.actual)+'</td></tr>').join('')+'</tbody></table>'
}
function service(data){
  const rows=data.scenarios
  const sum=key=>rows.reduce((n,r)=>n+r[key],0)
  $('service-note').textContent=sum('recommendation_matches')+' of '+sum('total')+' action sets matched. '+
    sum('safe_failures')+' requests failed without saving a turn.'
  $('service-rows').innerHTML=rows.map(r=>'<div><strong>'+r.recommendation_matches+' / '+r.total+'</strong>'+
    word(r.name).replace('json','JSON')+'<div class="bar"><i style="width:'+100*r.recommendation_matches/r.total+'%"></i></div>'+
    '<small>'+r.provider_calls+' provider attempts · '+r.failed_turns+' failed requests</small></div>').join('')
}
function execute(){
  const start=performance.now()
  pairs=suite(cases,labels);stats=report(pairs)
  const ms=(performance.now()-start).toFixed(1)
  metrics();matrix();refresh()
  return ms
}
function locationChange(){
  const id=location.hash.slice(1)||'overview'
  for(const a of document.querySelectorAll('nav a'))a.classList.toggle('active',a.hash==='#'+id)
  if(location.hash)$(id)?.scrollIntoView()
}
async function main(){
  let data,tests
  ;[cases,labels,data,tests]=await Promise.all(['cases','labels','replay','service-faults'].map(get))
  for (const f of conditions)$('fault').add(new Option(faults[f][0],f))
  for (const c of cases)$('case').add(new Option(c.id,c.id))
  const params=new URLSearchParams(location.search)
  $('fault').value=conditions.includes(params.get('fault'))?params.get('fault'):'hallucination'
  if(cases.some(c=>c.id===params.get('case')))$('case').value=params.get('case')
  execute();study(data);service(tests)
  $('views').onclick=e=>{if(e.target.dataset.view){view=e.target.dataset.view;matrix()}}
  $('matrix').onclick=e=>{
    if(e.target.matches('.cell'))select(Number(e.target.dataset.idx))
    if(e.target.matches('.row-name')){$('fault').value=e.target.closest('.row').dataset.fault;refresh()}
  }
  $('matrix').onkeydown=e=>{
    const node=e.target,step={ArrowUp:-40,ArrowDown:40,ArrowLeft:-1,ArrowRight:1}[e.key]
    if(node.matches('.cell')&&step){e.preventDefault();select(Number(node.dataset.idx)+step,true)}
  }
  $('matrix').onpointerover=e=>hint(e.target)
  $('matrix').onpointerleave=()=>hint(null)
  $('matrix').onfocusin=e=>hint(e.target)
  $('matrix').onfocusout=()=>hint(null)
  window.addEventListener('scroll',()=>hint(null))
  $('fault').onchange=$('case').onchange=refresh
  $('inject').onclick=()=>{mode='guarded';refresh();location.hash='trace';locationChange()}
  $('comparison').onclick=e=>{const b=e.target.closest('button');if(b){mode=b.dataset.mode;trace();$('comparison').querySelector('[aria-pressed=true]').focus({preventScroll:true})}}
  $('otlp').onclick=()=>download(pair.input.id+'-'+pair.input.fault+'-'+mode,otlp(pair,mode))
  $('export').onclick=()=>download('feedbackagents',{clock:'simulated',...stats,pairs})
  $('run').onclick=()=>{
    $('run').disabled=true;$('status').textContent='Running both policies…'
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
      const ms=execute()
      $('status').lastElementChild.textContent='400 pairs finished in '+ms+' ms locally · 800 simulated runs'
      $('run').disabled=false
    }))
  }
  $('in-rate').oninput=$('out-rate').oninput=cost
  window.addEventListener('hashchange',locationChange);locationChange()
}
main().catch(error=>{$('status').textContent='Could not load the benchmark. Reload this page to retry.';console.error(error)})
