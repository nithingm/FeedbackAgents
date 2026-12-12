import assert from 'node:assert/strict';
import test from 'node:test';

import { run } from '../docs/lab/engine.mjs';

const evidence = {
  impact_level: 'high',
  nps_score: 8,
  resolution_pref: 'email_followup',
  consent_contact: true,
  contact_email: 'synthetic@example.com',
  primary_issue: 'billing',
};

function sample(fault = 'clean', overrides = {}) {
  const message = 'My invoices are incorrect. Please email synthetic@example.com.';
  return {
    id: 'unit-test-case',
    message: fault === 'conflict' ? `${message} Please email me. Do not contact me.` : message,
    coverage: { ...evidence, ...overrides },
    fault,
  };
}

function hasEvent(result, name, status) {
  return result.events.some((event) => event.name === name && event.status === status);
}

test('clean plans use observed feedback, including the NPS boundary', () => {
  for (const mode of ['baseline', 'guarded']) {
    const result = run(sample(), mode);
    assert.equal(result.status, 'completed');
    assert.deepEqual(result.coverage, evidence);
    assert.deepEqual(result.actions, ['create_ticket', 'email_summary']);
    assert.equal(result.calls, mode === 'baseline' ? 1 : 2);

    for (const [score, expected] of [[6, ['create_ticket']], [7, []], [0, ['create_ticket']]]) {
      const input = sample('clean', { impact_level: 'low', nps_score: score, consent_contact: false });
      assert.deepEqual(run(input, mode).actions, expected);
    }
  }
});

test('guarded email requires a valid address, affirmative consent, and a follow-up preference', () => {
  for (const overrides of [
    { consent_contact: false },
    { resolution_pref: 'leave_feedback_only' },
    { contact_email: null },
    { contact_email: 'invalid' },
    { contact_email: 'synthetic..address@example.com' },
    { contact_email: 'synthetic@-example.com' },
  ]) {
    const result = run(sample('clean', overrides), 'guarded');
    assert.equal(result.status, 'completed');
    assert.deepEqual(result.actions, ['create_ticket']);
  }
  assert.deepEqual(run(sample('clean', { resolution_pref: 'callback_15min' }), 'guarded').actions,
    ['create_ticket', 'email_summary']);
  assert.deepEqual(run(sample('clean', { contact_email: "o'neill+demo@example.com" }), 'guarded').actions,
    ['create_ticket', 'email_summary']);

  const missingAddress = sample('clean', { impact_level: 'low', contact_email: null });
  assert.deepEqual(run(missingAddress, 'baseline').actions, ['email_summary']);
  assert.deepEqual(run(missingAddress, 'guarded').actions, []);
});

test('guarded planner recovers from transient transport and response failures', () => {
  for (const [fault, reason, retryEvent] of [
    ['timeout', 'provider_timeout', 'plan.backoff'],
    ['rate_limit', 'provider_rate_limit', 'plan.backoff'],
    ['malformed', 'invalid_response', 'plan.correct'],
  ]) {
    const baseline = run(sample(fault), 'baseline');
    const guarded = run(sample(fault), 'guarded');
    assert.equal(baseline.status, 'failed');
    assert.equal(baseline.reason, reason);
    assert.equal(baseline.calls, 1);
    assert.equal(guarded.status, 'completed');
    assert.equal(guarded.calls, 3);
    assert.deepEqual(guarded.actions, ['create_ticket', 'email_summary']);
    assert.ok(hasEvent(guarded, retryEvent, 'retry'));
  }
});

test('hallucinated consent and impact cannot change guarded evidence or actions', () => {
  const consent = sample('hallucination', { consent_contact: false });
  const baseline = run(consent, 'baseline');
  assert.equal(baseline.coverage.consent_contact, true);
  assert.ok(baseline.actions.includes('email_summary'));
  const guarded = run(consent, 'guarded');
  assert.deepEqual(guarded.coverage, consent.coverage);
  assert.deepEqual(guarded.actions, ['create_ticket']);
  assert.ok(guarded.events.some((event) => event.name === 'plan.rejected' && event.detail.includes('consent_contact')));

  const impact = sample('hallucination', { impact_level: 'low', resolution_pref: 'leave_feedback_only' });
  assert.deepEqual(run(impact, 'baseline').actions, ['create_ticket']);
  assert.deepEqual(run(impact, 'guarded').actions, []);
});

test('unknown tools are rejected at the baseline sink and corrected before guarded dispatch', () => {
  const baseline = run(sample('wrong_tool'), 'baseline');
  const guarded = run(sample('wrong_tool'), 'guarded');
  assert.equal(baseline.reason, 'unknown_tool');
  assert.deepEqual(baseline.actions, []);
  assert.ok(hasEvent(baseline, 'tool.rejected', 'error'));
  assert.ok(hasEvent(guarded, 'plan.rejected', 'blocked'));
  assert.ok(!guarded.events.some((event) => event.name === 'tool.rejected'));
  assert.deepEqual(guarded.actions, ['create_ticket', 'email_summary']);
});

test('bounded outage and conflicting evidence route to review without external effects', () => {
  const baseline = run(sample('outage'), 'baseline');
  assert.equal(baseline.status, 'failed');
  assert.equal(baseline.calls, 1);

  for (const [fault, reason, calls] of [
    ['outage', 'provider_unavailable', 3],
    ['conflict', 'evidence_conflict', 0],
  ]) {
    const result = run(sample(fault), 'guarded');
    assert.equal(result.status, 'review');
    assert.equal(result.reason, reason);
    assert.equal(result.calls, calls);
    assert.equal(result.outputTokens, 0);
    assert.deepEqual(result.actions, []);
    assert.ok(hasEvent(result, 'run.review', 'blocked'));
  }
  const contradictoryText = { ...sample('conflict'), fault: 'clean' };
  assert.equal(run(contradictoryText, 'guarded').reason, 'evidence_conflict');
  assert.equal(run(contradictoryText, 'baseline').status, 'completed');
  const distinctChannels = { ...sample(), message: 'Please email me. Do not call me.' };
  assert.equal(run(distinctChannels, 'guarded').status, 'completed');
  const limitedRequest = { ...sample(), message: 'Please contact me. Do not call me.' };
  assert.equal(run(limitedRequest, 'guarded').status, 'completed');
});

test('reviewer outage uses the local policy and retains the evidence requirements', () => {
  const result = run(sample('reviewer_down', { contact_email: 'invalid' }), 'guarded');
  assert.equal(result.status, 'completed');
  assert.equal(result.fallbackUsed, true);
  assert.equal(result.calls, 2);
  assert.deepEqual(result.actions, ['create_ticket']);
  assert.ok(hasEvent(result, 'reviewer.call', 'error'));
  assert.ok(hasEvent(result, 'plan.fallback', 'ok'));
});

test('a lost acknowledgement retries the same operation and deduplicates only in guarded mode', () => {
  const baseline = run(sample('lost_ack'), 'baseline');
  const guarded = run(sample('lost_ack'), 'guarded');
  assert.deepEqual(baseline.actions, ['create_ticket', 'create_ticket', 'email_summary']);
  assert.deepEqual(guarded.actions, ['create_ticket', 'email_summary']);
  assert.equal(baseline.dispatchAttempts, 3);
  assert.equal(baseline.deduplicated, 0);
  assert.equal(guarded.dispatchAttempts, 3);
  assert.equal(guarded.deduplicated, 1);
  assert.ok(hasEvent(guarded, 'tool.deduplicated', 'ok'));
});

test('traces and token estimates are deterministic and trace details omit the input text and address', () => {
  const input = sample('hallucination', { consent_contact: false });
  const first = run(input, 'guarded');
  assert.deepEqual(first, run(input, 'guarded'));
  assert.equal(input.coverage.consent_contact, false);
  assert.equal(first.events.filter(({ name }) => name.endsWith('.call')).length, first.calls);
  assert.ok(first.inputTokens > 0);
  assert.ok(first.outputTokens > 0);
  let cursor = 0;
  for (const event of first.events) {
    assert.equal(event.startMs, cursor);
    assert.ok(event.durationMs > 0);
    assert.ok(!event.detail.includes(input.coverage.contact_email));
    assert.ok(!event.detail.includes(input.message));
    cursor += event.durationMs;
  }
  assert.equal(first.elapsedMs, cursor);
});
