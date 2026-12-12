import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { run, firstProposal } from '../docs/lab/engine.mjs'
const base = JSON.parse(readFileSync(new URL('../docs/lab/cases.json', import.meta.url)))[0]
const bad = firstProposal({ ...base, fault: 'hallucination' })
test('repeating a fabricated permission never authorizes contact', () => {
  const input = { ...base, fault: 'clean', override: { plan: bad, repeat: true } }
  assert.deepEqual(run(input, 'baseline').actions, ['create_ticket', 'email_summary'])
  const result = run(input, 'guarded')
  assert.deepEqual(result.actions, [])
  assert.equal(result.status, 'review')
  assert.equal(result.calls, 3)
})
test('changing only the consent field leaves an unauthorized action', () => {
  const plan = { ...bad, updates: base.coverage }
  const input = { ...base, fault: 'clean', override: { plan, repeat: true } }
  assert.equal(run(input, 'guarded').reason, 'email_not_authorized')
  const fixed = run({ ...input, override: { plan, repeat: false } }, 'guarded')
  assert.deepEqual(fixed.actions, ['create_ticket'])
  assert.equal(fixed.status, 'completed')
})
