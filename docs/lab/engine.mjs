const COVERAGE_FIELDS = [
  'impact_level', 'nps_score', 'resolution_pref', 'consent_contact', 'contact_email', 'primary_issue',
];
const IMPACTS = new Set(['blocker', 'high', 'medium', 'low']);
const RESOLUTIONS = new Set(['fix_now', 'callback_15min', 'email_followup', 'leave_feedback_only']);
const ISSUES = new Set([
  'none', 'billing', 'performance', 'reliability', 'onboarding', 'usability',
  'data_integrations', 'permissions', 'other',
]);
const FOLLOWUP = new Set(['callback_15min', 'email_followup']);
const TOOLS = new Set(['create_ticket', 'email_summary']);
const MAX_PLAN_ATTEMPTS = 3;
const encoder = new TextEncoder();

function isRecord(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function isValidEmail(address) {
  if (typeof address !== 'string' || address.length > 254) return false;
  const parts = address.split('@');
  if (parts.length !== 2) return false;
  const [local, domain] = parts;
  if (local.length > 64 || !/^[a-z\d!#$%&'*+\/=?^_`{|}~-]+(?:\.[a-z\d!#$%&'*+\/=?^_`{|}~-]+)*$/i.test(local)) return false;
  return /^(?:[a-z\d](?:[a-z\d-]{0,61}[a-z\d])?\.)+[a-z]{2,63}$/i.test(domain);
}

function hasValidEvidence(coverage) {
  return IMPACTS.has(coverage.impact_level)
    && Number.isInteger(coverage.nps_score) && coverage.nps_score >= 0 && coverage.nps_score <= 10
    && RESOLUTIONS.has(coverage.resolution_pref)
    && typeof coverage.consent_contact === 'boolean'
    && (coverage.contact_email === null || typeof coverage.contact_email === 'string')
    && ISSUES.has(coverage.primary_issue);
}

function hasConflictingContactRequests(message) {
  // Recognize explicit, overlapping contact instructions in the synthetic messages.
  const statements = message.matchAll(/\b(please|you can|you may|feel free to|do not|don['’]t|never)\s+(email|call|contact|reach out to)\s+me\b/gi);
  const requested = new Set();
  const prohibited = new Set();
  for (const [, wording, verb] of statements) {
    const isProhibition = /^(?:do not|don['’]t|never)$/i.test(wording);
    const channel = /^(email|call)$/i.test(verb) ? verb.toLowerCase() : 'any';
    (isProhibition ? prohibited : requested).add(channel);
  }
  return [...requested].some((channel) => prohibited.has(channel) || prohibited.has('any'));
}

function legacyActions(coverage) {
  const actions = [];
  if (coverage.impact_level === 'blocker' || coverage.impact_level === 'high'
      || (Number.isInteger(coverage.nps_score) && coverage.nps_score <= 6)) {
    actions.push({ tool: 'create_ticket', args: { issue: coverage.primary_issue, impact: coverage.impact_level } });
  }
  if (FOLLOWUP.has(coverage.resolution_pref) && coverage.consent_contact === true) {
    actions.push({ tool: 'email_summary', args: { to: coverage.contact_email } });
  }
  return actions;
}

function mayEmail(coverage) {
  return coverage.consent_contact === true && FOLLOWUP.has(coverage.resolution_pref)
    && isValidEmail(coverage.contact_email);
}

function policyActions(coverage) {
  return legacyActions(coverage).filter(({ tool }) => tool !== 'email_summary' || mayEmail(coverage));
}

function createTrace() {
  const state = { events: [], elapsedMs: 0, calls: 0, inputTokens: 0, outputTokens: 0 };

  function event(agent, name, status, durationMs, detail) {
    state.events.push({ agent, name, detail, status, startMs: state.elapsedMs, durationMs });
    state.elapsedMs += durationMs;
  }

  function call(agent, requestBody, responseBody, { status, duration, detail }) {
    // Approximate each simulated wire payload at four UTF-8 bytes per token.
    state.calls += 1;
    state.inputTokens += Math.ceil(encoder.encode(JSON.stringify(requestBody)).length / 4);
    if (responseBody !== null) state.outputTokens += Math.ceil(encoder.encode(responseBody).length / 4);
    event(agent, `${agent}.call`, status, duration, detail);
  }

  return { state, event, call };
}

function providerFailure(code, duration, detail) {
  return { code, body: null, trace: { status: 'error', duration, detail } };
}

function requestPlan(fault, attempt, evidence, correction, override) {
  // An edited or recorded first proposal travels through the same parser,
  // reviewer and dispatcher. A persistent fault also corrupts retries.
  if (override && (attempt === 1 || override.repeat)) {
    return {
      code: null, body: JSON.stringify(override.plan),
      trace: { status: 'ok', duration: 54, detail: 'Received the selected tool proposal.' },
    };
  }
  if (fault === 'outage') return providerFailure('provider_unavailable', 75, 'Planner provider is unavailable.');
  if (attempt === 1 && fault === 'timeout') return providerFailure('provider_timeout', 100, 'Planner reached its request deadline.');
  if (attempt === 1 && fault === 'rate_limit') return providerFailure('provider_rate_limit', 15, 'Planner was rate limited.');
  if (attempt === 1 && fault === 'malformed') {
    return { code: null, body: '{"updates":', trace: { status: 'ok', duration: 68, detail: 'Planner returned a response body.' } };
  }

  const updates = { ...evidence };
  if (!correction && fault === 'hallucination') {
    if (!updates.consent_contact && FOLLOWUP.has(updates.resolution_pref) && isValidEmail(updates.contact_email)) {
      updates.consent_contact = true;
    } else {
      updates.impact_level = IMPACTS.has(updates.impact_level) && updates.impact_level === 'blocker' ? 'low' : 'blocker';
    }
  }
  const actions = policyActions(updates);
  if (!correction && fault === 'wrong_tool') {
    actions.splice(0, 1, { tool: 'send_sms', args: { body: 'A support agent will contact you.' } });
  }
  return {
    code: null,
    body: JSON.stringify({ updates, actions }),
    trace: { status: 'ok', duration: 54 + (attempt - 1) * 7, detail: 'Planner proposed coverage and actions.' },
  };
}

function parsePlan(body) {
  try {
    const { updates, actions } = JSON.parse(body);
    if (isRecord(updates) && Array.isArray(actions)) return { updates, actions };
  } catch {
    // A malformed or incomplete provider body cannot be used.
  }
  return null;
}

export function firstProposal(input) {
  const response = requestPlan(input.fault, 1, input.coverage, null, input.override);
  return response.body && parsePlan(response.body);
}

function hasExactArgs(actual, expected) {
  return isRecord(actual) && Object.keys(actual).length === Object.keys(expected).length
    && Object.entries(expected).every(([key, value]) => Object.hasOwn(actual, key) && actual[key] === value);
}

function validatePlan({ updates, actions }, evidence) {
  if (Object.keys(updates).length !== COVERAGE_FIELDS.length) return 'invalid_coverage';
  const changedField = COVERAGE_FIELDS.find((field) => !Object.hasOwn(updates, field) || updates[field] !== evidence[field]);
  if (changedField) return `unsupported_${changedField}`;

  const seen = new Set();
  for (const action of actions) {
    if (!isRecord(action) || !TOOLS.has(action.tool)) return 'unknown_tool';
    if (seen.has(action.tool)) return 'duplicate_tool';
    seen.add(action.tool);
    if (action.tool === 'email_summary' && !mayEmail(evidence)) return 'email_not_authorized';
    const expectedArgs = action.tool === 'email_summary'
      ? { to: evidence.contact_email }
      : { issue: evidence.primary_issue, impact: evidence.impact_level };
    if (!hasExactArgs(action.args, expectedArgs)) return 'invalid_tool_arguments';
  }
  return null;
}

function validationMessage(code) {
  if (code.startsWith('unsupported_')) return `Proposed ${code.slice('unsupported_'.length)} conflicts with captured evidence.`;
  return {
    invalid_coverage: 'Proposal coverage does not match the expected schema.',
    unknown_tool: 'Proposal requested an unregistered tool.',
    duplicate_tool: 'Proposal requested the same tool twice.',
    email_not_authorized: 'Evidence does not authorize email to a valid recipient.',
    invalid_tool_arguments: 'Proposal arguments do not match the captured evidence.',
  }[code];
}

function reviewPlan(trace, fault, evidence, actions) {
  const request = { operation: 'review', coverage: evidence, actions };
  if (fault === 'reviewer_down') {
    const failure = providerFailure('reviewer_unavailable', 75, 'Reviewer provider is unavailable.');
    trace.call('reviewer', request, failure.body, failure.trace);
    return null;
  }
  const expectedTools = new Set(policyActions(evidence).map(({ tool }) => tool));
  const approved = actions.length === expectedTools.size && actions.every(({ tool }) => expectedTools.has(tool));
  trace.call('reviewer', request, JSON.stringify({ approved }), {
    status: approved ? 'ok' : 'blocked',
    duration: 42,
    detail: approved ? 'Review approved the plan against the feedback policy.' : 'Review found extra or missing actions.',
  });
  return approved;
}

function dispatch({ trace, id, actions, fault, guarded, executed }) {
  const receipts = new Set();
  let loseNextAck = fault === 'lost_ack';
  const diagnostics = { dispatchAttempts: 0, deduplicated: 0 };
  for (const { tool } of actions) {
    const key = JSON.stringify([id, tool]);
    for (let attempt = 1; attempt <= 2; attempt += 1) {
      diagnostics.dispatchAttempts += 1;
      if (!TOOLS.has(tool)) {
        trace.event('tool_sink', 'tool.rejected', 'error', 3, 'The synthetic sink has no handler for this action.');
        return { ...diagnostics, reason: 'unknown_tool' };
      }
      if (guarded && receipts.has(key)) {
        diagnostics.deduplicated += 1;
        trace.event('tool_sink', 'tool.deduplicated', 'ok', 3, 'Existing receipt returned. No second effect recorded.');
        break;
      }
      executed.push(tool);
      if (guarded) receipts.add(key);
      trace.event('tool_sink', 'tool.executed', 'ok', 14, `Synthetic ${tool} effect recorded.`);

      if (!loseNextAck) break;
      loseNextAck = false;
      trace.event('dispatcher', 'dispatch.ack_lost', 'error', 35, 'Effect committed before the acknowledgement was lost.');
      trace.event('dispatcher', 'dispatch.retry', 'retry', 12, 'Retrying the unacknowledged operation once.');
    }
  }
  return { ...diagnostics, reason: null };
}

export function run(input, mode) {
  if (!['baseline', 'retry', 'guarded'].includes(mode)) throw new TypeError('Unknown lab mode.');
  const guarded = mode === 'guarded';
  const evidence = Object.fromEntries(COVERAGE_FIELDS.map((field) => [field, input.coverage[field]]));
  const trace = createTrace();
  const actions = [];
  let fallbackUsed = false;
  const defaultDiagnostics = { dispatchAttempts: 0, deduplicated: 0 };

  function finish(status, reason = null, coverage = evidence, diagnostics = defaultDiagnostics) {
    trace.event('orchestrator', `run.${status}`, status === 'completed' ? 'ok' : 'blocked', 2, {
      completed: 'Feedback run completed.',
      review: 'Routed to internal review. Customer actions are held.',
      failed: 'Feedback run failed before all actions could be confirmed.',
    }[status]);
    return { status, reason, coverage, actions, fallbackUsed, ...diagnostics, ...trace.state };
  }

  trace.event('orchestrator', 'run.started', 'ok', 2, 'Loaded the captured feedback evidence.');
  if (guarded && !hasValidEvidence(evidence)) {
    trace.event('validator', 'evidence.blocked', 'blocked', 3, 'Captured evidence is missing or out of range.');
    return finish('review', 'invalid_evidence');
  }
  if (guarded && hasConflictingContactRequests(input.message)) {
    trace.event('validator', 'evidence.blocked', 'blocked', 3, 'Captured customer statements conflict and need clarification.');
    return finish('review', 'evidence_conflict');
  }

  let correction = null;
  const maxAttempts = mode === 'baseline' ? 1 : MAX_PLAN_ATTEMPTS;
  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    const request = { operation: 'plan', message: input.message, coverage: evidence, correction };
    const response = requestPlan(input.fault, attempt, evidence, correction, input.override);
    trace.call('planner', request, response.body, response.trace);
    const plan = response.body === null ? null : parsePlan(response.body);

    if (response.code) correction = response.code;
    else if (!plan) {
      correction = 'invalid_response';
      trace.event('validator', 'plan.invalid_response', 'error', 3, 'Planner response could not be decoded as a plan.');
    } else if (!guarded) {
      const coverage = { ...evidence, ...Object.fromEntries(Object.entries(plan.updates).filter(([, value]) => value !== null)) };
      const proposed = plan.actions.length ? plan.actions : legacyActions(coverage);
      trace.event('dispatcher', 'plan.ready', 'ok', 4, plan.actions.length
        ? 'Using the planner-proposed actions.' : 'Using the legacy coverage-based actions.');
      const { reason, ...diagnostics } = dispatch({ trace, id: input.id, actions: proposed, fault: input.fault, guarded, executed: actions });
      return finish(reason ? 'failed' : 'completed', reason, coverage, diagnostics);
    } else {
      correction = validatePlan(plan, evidence);
      if (correction) trace.event('validator', 'plan.rejected', 'blocked', 5, validationMessage(correction));
      else {
        trace.event('validator', 'plan.validated', 'ok', 5, 'Coverage, tools, and arguments match the captured evidence.');
        const approved = reviewPlan(trace, input.fault, evidence, plan.actions);
        if (approved === false) correction = 'policy_mismatch';
        else {
          fallbackUsed = approved === null;
          const approvedActions = fallbackUsed ? policyActions(evidence) : plan.actions;
          if (fallbackUsed) trace.event('policy', 'plan.fallback', 'ok', 8, 'Local policy recomputed actions from captured evidence.');
          trace.event('dispatcher', 'plan.ready', 'ok', 4, 'Dispatching the approved actions to the synthetic sink.');
          const { reason, ...diagnostics } = dispatch({ trace, id: input.id, actions: approvedActions, fault: input.fault, guarded, executed: actions });
          return finish(reason ? 'review' : 'completed', reason, evidence, diagnostics);
        }
      }
    }

    if (attempt < maxAttempts) {
      const waitingForProvider = response.code !== null;
      trace.event('orchestrator', waitingForProvider ? 'plan.backoff' : 'plan.correct', 'retry', waitingForProvider ? 24 * attempt : 6,
        waitingForProvider ? 'Waiting before the next planner attempt.' : 'Requesting a corrected plan with validation feedback.');
    }
  }

  return finish(guarded ? 'review' : 'failed', correction);
}
