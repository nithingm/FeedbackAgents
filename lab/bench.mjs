import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {deepStrictEqual,equal} from 'node:assert'
import {suite,report,score,summarize} from '../docs/lab/evaluate.mjs'
import {run} from '../docs/lab/engine.mjs'
const file=name=>new URL('../docs/lab/'+name+'.json',import.meta.url)
const read=name=>JSON.parse(readFileSync(file(name)))
const cases=read('cases'), labels=read('labels')
equal(cases.length,40)
deepStrictEqual(cases.map(c=>c.id),Object.keys(labels))
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex')
const pairs=suite(cases,labels)
equal(pairs.length,400)
// Separate ablation. Retry transient provider errors and malformed JSON, with
// the same budget as guarded mode and no extra reviewer or policy checks.
const ablation=pairs.map(({input})=>{
  const r=run(structuredClone(input),'retry')
  return {retry:{...r,...score(input,labels[input.id],r)}}
})
const result={dataset:hash([cases,labels]),runs:hash(pairs),...report(pairs),
  retryOnly:summarize(ablation,'retry'),retryHash:hash(ablation)}
console.log('Retry only',result.retryOnly)
console.log(result.total)
if(process.argv.includes('--write'))writeFileSync(file('results'),JSON.stringify(result,null,2)+'\n')
else deepStrictEqual(result,read('results'))
