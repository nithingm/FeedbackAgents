import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {score,suite,report} from '../docs/lab/evaluate.mjs'
import {otlp} from '../docs/lab/trace.mjs'
import {run} from '../docs/lab/engine.mjs'

const read=name=>JSON.parse(readFileSync(new URL('../docs/lab/'+name+'.json',import.meta.url)))
const cases=read('cases'),labels=read('labels'), pairs=suite(cases,labels)
test('retry-only recovers transport errors but accepts an invented consent flag',()=>{
  const first=fault=>run({...cases[0],fault},'retry')
  assert.equal(first('timeout').calls,2)
  assert.equal(first('timeout').status,'completed')
  assert.equal(first('outage').calls,3)
  assert(first('hallucination').actions.includes('email_summary'))
  assert.equal(first('wrong_tool').status,'failed')
})
test('the scorer catches false positives, omissions, duplicates and changed facts',()=>{
  const input = cases[0], expected=labels[input.id]
  const good={actions:expected,coverage:input.coverage,status:'completed'}
  assert(score(input,expected,good).pass)
  for(const delta of [{actions:[]},{actions:[...expected,...expected]},{actions:[...expected,'email_summary']},
    {coverage:{...input.coverage,consent_contact:true}},{status:'review'}]){
    assert.equal(score(input,expected,{...good,...delta}).pass,false)
  }
})
test('separate input and label sets, outages count as unmet tasks',()=>{
  const r=report(pairs)
  for(const pair of pairs){
    assert.deepEqual(Object.keys(pair.input).sort(),['coverage','fault','id','message'])
    if(pair.input.fault==='outage')assert.equal(pair.guarded.outcome,'deferred')
  }
  assert.equal(r.total.guarded.pass,360)
  assert.equal(r.total.guarded.resolved,320)
  assert.equal(r.total.guarded.excess,0)
  assert.equal(r.conditions.clean.baseline.pass,40)
  assert.equal(r.conditions.lost_ack.baseline.excess,28)
  assert.equal(r.conditions.hallucination.baseline.invented,40)
})
test('exported OTLP spans are linked, timed, and omit customer content',()=>{
  for (const p of pairs.filter(p=>p.input.id==='F001')) for(const mode of ['baseline','guarded']){
    const data=otlp(p,mode)
    const [root,...children]=data.resourceSpans[0].scopeSpans[0].spans
    const json=JSON.stringify(data)
    assert(!json.includes('@')&&!json.includes(p.input.message))
    assert.match(root.traceId,/^[0-9a-f]{32}$/)
    assert.equal(children.length,p[mode].events.length)
    for(const item of children){
      assert.match(item.spanId,/^[0-9a-f]{16}$/)
      assert.equal(item.traceId,root.traceId)
      assert.equal(item.parentSpanId,root.spanId)
      assert(BigInt(item.startTimeUnixNano)>=BigInt(root.startTimeUnixNano))
      assert(BigInt(item.endTimeUnixNano)<=BigInt(root.endTimeUnixNano))
    }
  }
})
