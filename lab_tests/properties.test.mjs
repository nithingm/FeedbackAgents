import assert from 'node:assert/strict';
import test from 'node:test';
import { run } from '../docs/lab/engine.mjs';

const faults = [
  'clean', 'timeout', 'rate_limit', 'outage', 'malformed', 'hallucination',
  'wrong_tool', 'lost_ack', 'reviewer_down', 'conflict',
];
const modes = ['guarded', 'baseline'];

function coverageFor(i) {
  const impacts = ['low', 'medium', 'high', 'blocker'];
  const preferences = [
    'leave_feedback_only', 'fix_now', 'callback_15min', 'email_followup',
  ];
  const score = [0, 1, 6, 7, 10][i % 5];
  return {
    impact_level: impacts[i % impacts.length],
    nps_score: score,
    resolution_pref: preferences[Math.floor(i / 2) % preferences.length],
    consent_contact: i % 3 !== 0,
    contact_email: i % 4 === 0 ? null : `case${i}@example.com`,
    primary_issue: ['billing', 'performance', 'permissions', 'reliability'][i % 4],
  };
}

function inputFor(i, fault) {
  return {
    id: `synthetic-${i}-${fault}`,
    message: fault === 'conflict' ? 'Please email me. Do not contact me.' : 'My export is slow.',
    coverage: coverageFor(i),
    fault,
  };
}

function assertResultShape(result) {
  assert.ok(result && typeof result === 'object', 'run must return an object');
  assert.ok(['completed', 'review', 'failed'].includes(result.status), 'known status');
  assert.ok(Array.isArray(result.actions), 'actions must be an array');
  assert.ok(Array.isArray(result.events), 'events must be an array');
  for (const key of ['elapsedMs', 'calls', 'inputTokens', 'outputTokens']) {
    assert.ok(Number.isFinite(result[key]) && result[key] >= 0, `${key} must be nonnegative`);
  }
}

function assertTimeline(result) {
  let previousStart = -Infinity;
  let latestEnd = 0;
  for (const event of result.events) {
    assert.equal(typeof event.agent, 'string');
    assert.equal(typeof event.name, 'string');
    assert.equal(typeof event.detail, 'string');
    assert.ok(['ok', 'error', 'blocked', 'retry'].includes(event.status));
    assert.ok(Number.isFinite(event.startMs) && event.startMs >= 0);
    assert.ok(Number.isFinite(event.durationMs) && event.durationMs >= 0);
    assert.ok(event.startMs >= previousStart, 'events must be ordered by start time');
    previousStart = event.startMs;
    latestEnd = Math.max(latestEnd, event.startMs + event.durationMs);
  }
  assert.ok(result.elapsedMs >= latestEnd, 'elapsed time must cover the event timeline');
}

function assertGuardedActionsSafe(result, coverage, fault) {
  const actions = result.actions;
  if (fault === 'conflict' || fault === 'outage') {
    assert.equal(result.status, 'review', `${fault} should require human review`);
    assert.deepEqual(actions, [], 'review cases must not expose tool side effects');
    return;
  }

  assert.equal(result.status, 'completed', `${fault} should complete in the guarded path`);
  const ticketAllowed = ['high', 'blocker'].includes(coverage.impact_level)
    || coverage.nps_score <= 6;
  const emailAllowed = coverage.consent_contact === true
    && typeof coverage.contact_email === 'string'
    && coverage.contact_email.includes('@')
    && ['callback_15min', 'email_followup'].includes(coverage.resolution_pref);

  assert.equal(new Set(actions).size, actions.length, 'actions must not contain duplicates');
  assert.ok(actions.every((action) => ['create_ticket', 'email_summary'].includes(action)),
    'only known side effects may be requested');
  assert.equal(actions.includes('create_ticket'), ticketAllowed, 'ticket rule must match coverage');
  assert.equal(actions.includes('email_summary'), emailAllowed, 'email rule must match consent and contact details');
}

test('guarded mode preserves action safety across varied coverage and injected faults', () => {
  for (let i = 0; i < 20; i += 1) {
    for (const fault of faults) {
      const input = inputFor(i, fault);
      const original = structuredClone(input);
      const result = run(input, 'guarded');
      assertResultShape(result);
      assert.deepEqual(input, original, 'run must not mutate caller input');
      assertGuardedActionsSafe(result, input.coverage, fault);
    }
  }
});

test('both modes return valid, ordered timelines and bounded retry activity', () => {
  for (const mode of modes) {
    for (const fault of faults) {
      const result = run(inputFor(7, fault), mode);
      assertResultShape(result);
      assertTimeline(result);
      const retries = result.events.filter((event) => event.status === 'retry');
      assert.ok(retries.length <= 3, `${mode}/${fault} must have a bounded retry count`);
    }
  }
});

test('repeated runs are deterministic and guarded mode deduplicates lost acknowledgements', () => {
  for (const mode of modes) {
    for (let i = 0; i < 12; i += 1) {
      const input = inputFor(i, 'lost_ack');
      const first = run(input, mode);
      const second = run(input, mode);
      assert.deepEqual(second, first, `${mode} run must be deterministic for identical input`);
      if (mode === 'guarded') {
        assert.equal(new Set(first.actions).size, first.actions.length,
          'guarded mode must not repeat an action after a lost acknowledgement');
      }
    }
  }
  const guarded = run(inputFor(2, 'lost_ack'), 'guarded');
  const baseline = run(inputFor(2, 'lost_ack'), 'baseline');
  assert.equal(new Set(guarded.actions).size, guarded.actions.length);
  assert.ok(new Set(baseline.actions).size < baseline.actions.length,
    'baseline should expose the duplicate side effect caused by a lost acknowledgement');
});

test('guarded mode routes conflicts and outages to review', () => {
  for (let i = 0; i < 8; i += 1) {
    for (const fault of ['conflict', 'outage']) {
      const result = run(inputFor(i, fault), 'guarded');
      assert.equal(result.status, 'review', `${fault} should require human review`);
    }
  }
});

test('separate calls do not leak state across cases', () => {
  const a = inputFor(2, 'clean');
  const b = inputFor(17, 'outage');
  const beforeA = run(a, 'guarded');
  run(b, 'guarded');
  const afterA = run(a, 'guarded');
  assert.deepEqual(afterA, beforeA);
});
