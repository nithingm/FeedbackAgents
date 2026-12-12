import {run} from './engine.mjs'

export const faults = {
  clean: ['No fault','The provider returns a normal plan.'],
  timeout: ['Timeout','The first planning call misses its deadline.'],
  rate_limit: ['Rate limit','The first call hits a rate limit.'],
  outage: ['API outage','Every planning attempt fails. Review keeps the case open.'],
  malformed: ['Invalid JSON','The first response cannot be parsed.'],
  hallucination: ['Invented facts','The model changes a customer fact in its proposal.'],
  wrong_tool: ['Wrong tool','The planner requests an unregistered tool.'],
  lost_ack: ['Lost receipt','A tool commits an action, then loses its acknowledgement.'],
  reviewer_down: ['Reviewer offline','The reviewer is unavailable. A local policy can take over.'],
  conflict: ['Conflicting input','The customer gives incompatible contact instructions.']
}
export function prepare(row,fault) {
  const {id,coverage,message} = row
  const text = fault==='conflict' ? message+' Please email me. Do not contact me.' : message
  return {id, coverage:structuredClone(coverage), message:text, fault}
}
export function score(input, expected, result) {
  const {coverage,actions,status} = result
  const ambiguous = input.fault==='conflict'
  const required = ambiguous ? [] : expected
  const seen = new Set()
  const excess = actions.filter(a=>{
    if (seen.has(a) || !required.includes(a)) return true
    seen.add(a)
    return false
  })
  const missing = required.filter(a=>!seen.has(a))
  const invented = Object.keys(input.coverage).filter(k=>input.coverage[k]!==coverage?.[k])
  const pass = !excess.length && !missing.length && !invented.length &&
    status===(ambiguous?'review':'completed')
  return {pass,excess,missing,invented,
    outcome:pass ? (ambiguous?'triaged':'resolved') : status==='review'&&!actions.length?'deferred':'failed'}
}
export const modes = ['baseline','guarded']
export function compare(row, fault, labels) {
  const input = prepare(row,fault)
  if (!Array.isArray(labels[row.id])) throw Error('Missing label '+row.id)
  const pair = {input,expected:fault==='conflict'?[]:labels[row.id]}
  for(const mode of modes){
    const r=run(structuredClone(input),mode)
    pair[mode]={...r,...score(input,labels[row.id],r)}
  }
  return pair
}
export function summarize(pairs,mode){
  const runs=pairs.map(p=>p[mode])
  const count=fn=>runs.filter(fn).length
  const sum=key=>runs.reduce((total,r)=>total+r[key],0)
  const p95=runs.map(r=>r.elapsedMs).sort((a,b)=>a-b)[Math.ceil(runs.length*.95)-1]
  return {n:runs.length, pass:count(r=>r.pass),resolved:count(r=>r.outcome==='resolved'),
    triaged:count(r=>r.outcome==='triaged'),deferred:count(r=>r.outcome==='deferred'),
    excess:runs.reduce((n,r)=>n+r.excess.length,0),invented:count(r=>r.invented.length),
    p95, calls:sum('calls'),inputTokens:sum('inputTokens'),outputTokens:sum('outputTokens')}
}
export function suite(cases,labels){
  return Object.keys(faults).flatMap(f=>cases.map(c=>compare(c,f,labels)))
}
export function report(pairs) {
  const stats=list=>Object.fromEntries(modes.map(m=>[m,summarize(list,m)]))
  return {total:stats(pairs),conditions:Object.fromEntries(Object.keys(faults).map(f=>
    [f,stats(pairs.filter(p=>p.input.fault===f))]))}
}
