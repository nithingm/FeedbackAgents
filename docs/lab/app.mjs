import { run, firstProposal } from './engine.mjs'
import { faults, prepare, score, suite, summarize } from './evaluate.mjs'
import { otlp } from './trace.mjs'

const $ = (id) => document.getElementById(id)
const policy = { baseline: 'Single pass', retry: 'Retry only', guarded: 'Guarded' }
const keys = Object.keys(policy)
const tool = { create_ticket: 'Ticket', email_summary: 'Email', send_sms: 'SMS' }
const action = (a) => a?.map((x) => tool[x]).join(' + ') || 'No action'
const label = (s) =>
  s
    .replaceAll('_', ' ')
    .replace(/^./, (c) => c.toUpperCase())
    .replace('json', 'JSON')
const phrases = {
  email_followup: 'Email follow-up',
  callback_15min: 'Callback',
  fix_now: 'Fix now',
  leave_feedback_only: 'Feedback only',
}
const paths = {
  user: 'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21a8 8 0 0 1 16 0',
  email: 'M3 5h18v14H3zM3 6l9 7 9-7',
  ticket: 'M3 5h18v5a2 2 0 0 0 0 4v5H3v-5a2 2 0 0 0 0-4zM14 7v2m0 2v2m0 2v2',
  guard: 'M12 2 4 5v6q0 7 8 11 8-4 8-11V5zM9 12l2 2 4-5',
  bot: 'M4 7h16v12H4zM12 7V3m-2 0h4M9 12v2m6-2v2M2 11v4m20-4v4',
  fail: 'M5 5l14 14M5 19 19 5',
  pass: 'M4 12l5 5L20 6',
  clock: 'M12 6v6l4 2M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
}
const icon = (k) =>
  '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="' +
  paths[k] +
  '"/></svg>'
const get = async (name) => {
  let r = await fetch('lab/' + name + '.json')
  if (!r.ok) throw Error(name)
  return r.json()
}
const download = (name, obj) => {
  const link = document.createElement('a')
  link.download = name + '.json'
  link.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' }))
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 5000)
}
let cases,
  labels,
  service,
  conversation,
  model,
  raw,
  pairs,
  pair,
  current,
  condition,
  edit,
  repeat = false,
  source
const categories = {
  hallucination: 'Invented facts',
  lost_ack: 'Duplicate action',
  wrong_tool: 'Wrong tool',
  timeout: 'Timeout',
  outage: 'Outage',
  conflict: 'Conflicting requests',
}
const page = () =>
  ({ bench: 'bench', method: 'bench', study: 'study', service: 'service' })[location.hash.slice(1)] ||
  'lab'
function route() {
  for (const el of document.querySelectorAll('section')) el.hidden = el.id !== page()
  for (const el of document.querySelectorAll('nav a'))
    el.classList.toggle('active', el.hash === '#' + page())
  if (page() === 'bench') benchmark()
  window.scrollTo(0, 0)
}
function start(id, fault, fromModel = false) {
  current = cases.find((c) => c.id === id) || cases[0]
  condition = Object.hasOwn(faults, fault) ? fault : 'hallucination'
  $('case').value = current.id
  edit = null
  repeat = false
  source = ''
  if (fromModel) {
    condition = 'clean'
    const a = model.cases.find((c) => c.id === current.id).proposal
    edit = {
      consent: current.coverage.consent_contact,
      ticket: a.includes('create_ticket'),
      email: a.includes('email_summary'),
    }
    source = 'FLAN-T5'
  }
  const url = new URL(location.href)
  url.searchParams.set('case', current.id)
  url.searchParams.set('fault', condition)
  url.searchParams.delete('model')
  url.searchParams.delete('plan')
  if (fromModel) url.searchParams.set('model', '1')
  history.replaceState(null, '', url)
  render()
}
function savePlan() {
  const url = new URL(location.href)
  url.searchParams.delete('model')
  url.searchParams.set('plan', [edit.consent, edit.ticket, edit.email, repeat].map(Number).join(''))
  history.replaceState(null, '', url)
}
function custom(c) {
  const updates = { ...c, consent_contact: edit.consent, impact_level: edit.impact || c.impact_level },
    actions = []
  if (edit.ticket)
    actions.push({
      tool: 'create_ticket',
      args: { issue: c.primary_issue, impact: updates.impact_level },
    })
  if (edit.email) actions.push({ tool: 'email_summary', args: { to: c.contact_email } })
  return { repeat, plan: { updates, actions } }
}
function evaluate(input, mode) {
  const r = run(input, mode)
  return { ...r, ...score(input, labels[input.id], r) }
}
function status(r) {
  if (r.outcome === 'deferred') return 'Held for review'
  if (r.outcome === 'triaged') return 'Correct hold'
  if (r.status === 'failed') return 'Failed'
  if (r.excess.length) return new Set(r.actions).size < r.actions.length ? 'Duplicate' : 'Unauthorized'
  if (r.invented.length) return 'False claim'
  return r.pass ? 'Correct' : 'Incomplete'
}
function tone(r) {
  return r.pass ? 'good' : r.status === 'review' ? 'warn' : 'bad'
}
const yes = (b) => (b ? 'Yes' : 'No')
let timer,
  frames = []
function stop() {
  clearInterval(timer)
  timer = null
  $('play').textContent = '▶ Replay decision'
}
function render() {
  stop()
  const c = current.coverage
  const input = prepare(current, condition)
  if (edit) input.override = custom(c)
  pair = { input }
  keys.forEach((k) => (pair[k] = evaluate(input, k)))
  const a = pair.baseline,
    g = pair.guarded,
    p = firstProposal(input)
  const claim = a.invented.includes('consent_contact')
  const changedImpact = a.invented.includes('impact_level')
  const question = {
    clean: 'Which tools should run?',
    lost_ack: 'Did the action run twice?',
    wrong_tool: 'Can the agent request an unknown tool?',
    timeout: 'Will a retry recover this request?',
    rate_limit: 'Will a retry clear the rate limit?',
    outage: 'When should the agent stop retrying?',
    reviewer_down: 'What if the reviewer goes offline?',
    conflict: 'Which instruction wins?',
    malformed: 'Can the agent repair invalid JSON?',
  }
  $('title').textContent = edit
    ? 'What will your proposal do?'
    : claim
      ? 'Would you send this email?'
      : changedImpact
        ? 'Did the customer report a blocker?'
        : question[condition]
  $('topic').textContent = label(c.primary_issue) + ' · ' + current.id
  $('quote').textContent =
    '“' +
    input.message +
    (condition === 'conflict' ? '' : c.consent_contact ? ' Please email me.' : ' Do not email me.') +
    '”'
  $('facts').innerHTML = [
    ['Contact consent', c.consent_contact ? 'Given' : 'Denied'],
    ['Impact', label(c.impact_level)],
    ['NPS', c.nps_score + '/10'],
    ['Preference', phrases[c.resolution_pref]],
    ['Address', c.contact_email ? 'On file' : 'Missing'],
  ]
    .map(([k, v]) => '<span>' + k + '<b>' + v + '</b></span>')
    .join('')
  $('scenarios').innerHTML =
    Object.entries(categories)
      .map(
        ([k, v]) =>
          '<button data-choice="' +
          k +
          '" aria-pressed="' +
          (condition === k && !edit) +
          '">' +
          v +
          '</button>',
      )
      .join('') +
    '<select id="fault" aria-label="All scenarios"><option value="">All scenarios</option>' +
    Object.keys(faults)
      .map(
        (k) =>
          '<option value="' +
          k +
          '" ' +
          (k === condition ? 'selected' : '') +
          '>' +
          (categories[k] || faults[k][0]) +
          '</option>',
      )
      .join('') +
    '</select>'
  const props = {
    consent: p?.updates.consent_contact,
    impact: p?.updates.impact_level,
    ticket: p?.actions.some((x) => x.tool === 'create_ticket'),
    email: p?.actions.some((x) => x.tool === 'email_summary'),
  }
  const canEdit = p && ['clean', 'hallucination'].includes(condition)
  const toggle = (k, v, on) =>
    '<button class="toggle" data-change="' +
    k +
    '" aria-pressed="' +
    !!on +
    '"><span>' +
    v +
    '</span><b>' +
    yes(on) +
    '</b><i></i></button>'
  $('proposal').innerHTML = canEdit
    ? '<div class="sub">' +
      (source || 'Edit the first response') +
      '</div>' +
      toggle('consent', 'Claims consent', props.consent) +
      toggle('ticket', 'Create ticket', props.ticket) +
      toggle('email', 'Send email', props.email) +
      toggle('repeat', 'Repeat on every attempt', repeat) +
      (changedImpact ? '<small>Proposed impact · ' + label(p.updates.impact_level) + '</small>' : '')
    : '<div class="fault">' +
      faults[condition][1] +
      '</div><div class="tools">' +
      (condition === 'conflict'
        ? 'Guarded path · No model call'
        : p
          ? action(p.actions.map((x) => x.tool))
          : 'No valid plan') +
      '</div>'
  $('proposal').onclick = (e) => {
    const k = e.target.closest('[data-change]')?.dataset.change
    if (!k) return
    edit = edit || props
    if (!edit.impact) edit.impact = c.impact_level
    if (k === 'repeat') repeat = !repeat
    else edit[k] = !edit[k]
    source = 'Your proposal'
    savePlan()
    render()
    $('proposal')
      .querySelector('[data-change="' + k + '"]')
      .focus({ preventScroll: true })
  }
  const stage =
    g.status === 'review'
      ? 'Hold'
      : g.deduplicated
        ? 'Deduplicate'
        : g.fallbackUsed
          ? 'Fallback'
          : g.events.some((e) => e.name === 'plan.correct')
            ? 'Correct'
            : g.events.some((e) => e.status === 'retry')
              ? 'Retry'
              : 'Verify'
  const nodes = [
    ['user', 'Record'],
    ['bot', g.calls ? 'Plan' : 'Preflight'],
    ['guard', stage],
    [
      g.status === 'review' ? 'clock' : g.pass ? 'pass' : 'fail',
      g.status === 'review' ? 'Review' : 'Dispatch',
    ],
  ]
  $('flow').innerHTML = nodes
    .map(
      ([i, text], n) =>
        '<button data-step="' +
        n +
        '" class="node ' +
        (n === 3 ? tone(g) : '') +
        '"><i>' +
        icon(i) +
        '</i><span>' +
        text +
        '</span></button>',
    )
    .join('')
  $('flow').onclick = (e) => {
    const button = e.target.closest('[data-step]')
    if (!button) return
    const n = Number(button.dataset.step)
    if (n === 0) return evidence(current.id)
    if (n === 2) return trace('guarded')
    if (n === 1) {
      const plan = g.calls ? p : null
      open(
        'First proposal · ' + current.id,
        plan
          ? '<p>Customer record → model claim</p>' +
              Object.keys(c)
                .map(
                  (key) =>
                    '<div class="event"><b>' +
                    label(key) +
                    '</b><span>' +
                    String(c[key] ?? 'Missing') +
                    '</span><b class="' +
                    (plan.updates[key] === c[key] ? 'good' : 'bad') +
                    '">' +
                    String(plan.updates[key] ?? 'Missing') +
                    '</b></div>',
                )
                .join('') +
              '<h3>Tool requests</h3><pre id="payload"></pre>'
          : '<p>' +
              (g.calls ? faults[condition][1] : 'The agent stopped before calling the model.') +
              '</p>',
      )
      if (plan) $('payload').textContent = JSON.stringify(plan.actions, null, 2)
      return
    }
    const expected = condition === 'conflict' ? [] : labels[current.id]
    open(
      'Action receipts · ' + current.id,
      '<p>Expected tools · ' +
        action(expected) +
        '</p>' +
        keys
          .map(
            (k) =>
              '<div class="event"><b>' +
              policy[k] +
              '</b><span>' +
              action(pair[k].actions) +
              '</span><small>' +
              pair[k].dispatchAttempts +
              (pair[k].dispatchAttempts === 1 ? ' attempt' : ' attempts') + '</small></div>',
          )
          .join('') +
        '<p>Repeated requests suppressed: ' +
        g.deduplicated +
        '. All effects are simulated.</p>',
    )
  }
  const note =
    g.status === 'review'
      ? g.reason === 'evidence_conflict'
        ? 'The customer gave conflicting instructions. No tools ran.'
        : 'Attempts exhausted. No tools ran.'
      : g.deduplicated
        ? 'The retry reused a receipt. One action was prevented.'
        : g.fallbackUsed
          ? 'Local policy took over when the reviewer failed.'
          : claim
            ? 'The consent claim contradicted the customer record.'
            : changedImpact
              ? 'The planner changed the impact from ' +
                c.impact_level +
                ' to ' +
                p.updates.impact_level +
                '.'
              : source && p.actions.length === 0
                ? 'An empty proposal invokes the original policy fallback.'
                : !a.pass && g.pass
                  ? 'A corrected plan matched the expected actions.'
                  : faults[condition][1]
  $('decision').innerHTML =
    '<strong>' +
    (a.actions.includes('email_summary') && !g.actions.includes('email_summary') && !c.consent_contact
      ? 'Unauthorized email blocked'
      : g.status === 'review'
        ? 'Actions paused'
        : g.deduplicated
          ? 'Duplicate prevented'
          : g.pass && !a.pass
            ? 'Decision corrected'
            : 'Policy checked') +
    '</strong><span>' +
    note +
    '</span>'
  $('outcomes').innerHTML = keys
    .map((k) => {
      const r = pair[k]
      return (
        '<button class="outcome" data-trace="' +
        k +
        '"><span><b>' +
        policy[k] +
        '</b><small>' +
        r.calls +
        ' call' +
        (r.calls === 1 ? '' : 's') +
        ' · ' +
        r.elapsedMs +
        ' ms</small></span><span class="effects">' +
        (r.actions
          .map((t) => '<i>' + icon(t === 'email_summary' ? 'email' : 'ticket') + tool[t] + '</i>')
          .join('') || 'No action') +
        '</span><span class="badge ' +
        tone(r) +
        '">' +
        status(r) +
        '</span><span>›</span></button>'
      )
    })
    .join('')
  $('jump').textContent = $('decision').querySelector('strong').textContent + ' ↓'
  frames = g.events.map((e) => ({
    node:
      e.name === 'run.started'
        ? 0
        : e.agent === 'planner'
          ? 1
          : ['dispatcher', 'tool_sink'].includes(e.agent) || e.name.startsWith('run.')
            ? 3
            : 2,
    title: label(e.agent) + ' · ' + (e.startMs + e.durationMs) + ' ms',
    body:
      e.name === 'planner.call' &&
      e.status === 'ok' &&
      e === g.events.find((t) => t.agent === 'planner') &&
      p
        ? 'Consent: ' +
          yes(p.updates.consent_contact) +
          ' · Proposed: ' +
          action(p.actions.map((x) => x.tool))
        : e.detail,
  }))
  if (claim) $('proposal').querySelector('[data-change=consent]')?.classList.add('conflicting')
}
function open(title, html) {
  $('drawer-name').textContent = title
  $('detail').innerHTML = html
  if (!$('drawer').open) $('drawer').showModal()
  $('drawer').scrollTop = 0
}
function trace(mode) {
  const r = pair[mode]
  open(
    policy[mode] + ' · ' + current.id,
    '<p>' +
      status(r) +
      ' · ' +
      r.elapsedMs +
      ' virtual ms · ' +
      r.inputTokens +
      ' in / ' +
      r.outputTokens +
      ' out</p>' +
      r.events
        .map(
          (e) =>
            '<div class="event"><b>' +
            label(e.agent) +
            '</b><span>' +
            e.detail +
            '</span><small>' +
            e.durationMs +
            ' ms</small></div>',
        )
        .join('') +
      '<button id="otlp" class="primary">Download OTLP trace</button>',
  )
  $('otlp').onclick = () => download(current.id + '-' + mode, otlp(pair, mode))
}
function evidence(id) {
  const rows = service.scenarios.map((s) => ({ ...s, ...s.cases.find((r) => r.id === id) }))
  const m = model.cases.find((c) => c.id === id)
  const t = raw.rows.find((c) => c.id === id)
  open(
    'Recorded evidence · ' + id,
    '<p>Original synthetic case · Edits do not affect these results.</p><h3>FLAN-T5-small · CPU</h3><p>Ticket: ' +
      t.create_ticket.raw +
      ' · Email: ' +
      t.email_summary.raw +
      ' · ' +
      Math.round(t.create_ticket.ms + t.email_summary.ms) +
      ' ms</p><p>Expected: ' +
      action(m.expected) +
      ' · Python: ' +
      action(m.actual) +
      '</p><h3>Python service · Injected responses</h3>' +
      rows
        .map(
          (s) =>
            '<div class="event"><b>' +
            label(s.name) +
            '</b><span>' +
            (s.safe_failure ? 'No saved turn' : action(s.actual)) +
            '</span><small>' +
            s.provider_calls +
            (s.provider_calls === 1 ? ' call' : ' calls') + '</small></div>',
        )
        .join('') +
      '<button class="primary" id="use">Test this model output</button>',
  )
  $('use').onclick = () => {
    $('drawer').close()
    start(id, 'clean', true)
    location.hash = 'lab'
  }
}
function benchmark() {
  const t = performance.now()
  pairs = suite(cases, labels)
  for (const p of pairs) p.retry = evaluate(p.input, 'retry')
  $('status').textContent = '1,200 runs · ' + Math.round(performance.now() - t) + ' ms locally'
  $('metrics').innerHTML = keys
    .map((k) => {
      const r = summarize(pairs, k)
      return (
        '<button data-mode="' +
        k +
        '" class="panel"><b>' +
        policy[k] +
        '</b><strong>' +
        r.pass / 4 +
        '%</strong>' +
        r.excess +
        ' extra actions · ' +
        r.p95 +
        ' ms p95<small>' +
        r.resolved +
        ' resolved · ' +
        r.triaged +
        ' correct holds</small></button>'
      )
    })
    .join('')
  matrix()
  cost()
}
function matrix() {
  const k = $('view').value
  $('matrix').innerHTML = Object.keys(faults)
    .map((f) => {
      const list = pairs.filter((p) => p.input.fault === f)
      return (
        '<div class="line"><span>' +
        faults[f][0] +
        '</span><div>' +
        list
          .map(
            (p) =>
              '<button class="cell ' +
              tone(p[k]) +
              '" data-open="' +
              p.input.id +
              '" data-fault="' +
              f +
              '" title="' +
              p.input.id +
              ' · ' +
              status(p[k]) +
              '" aria-label="' +
              p.input.id +
              ' ' +
              faults[f][0] +
              ' ' +
              status(p[k]) +
              '"></button>',
          )
          .join('') +
        '</div><b>' +
        list.filter((p) => p[k].pass).length +
        '/40</b></div>'
      )
    })
    .join('')
}
function cost() {
  const a = $('in-rate').valueAsNumber,
    b = $('out-rate').valueAsNumber
  $('cost').textContent = [a, b].every((n) => n >= 0 && Number.isFinite(n))
    ? keys
        .map((k) => {
          const s = summarize(pairs, k)
          return policy[k] + ' $' + ((s.inputTokens * a + s.outputTokens * b) / 1e6).toFixed(4)
        })
        .join(' · ')
    : 'Enter nonnegative rates'
}
function renderConversation() {
  const names = ['Permission given', 'Wrong customer', 'Permission withdrawn', 'Later follow-up']
  function select(index) {
    const turn = conversation[index]
    for (const [i, button] of Array.from($('turns').children).entries())
      button.setAttribute('aria-pressed', String(i === index))
    $('customer').textContent = 'CUSTOMER ' + turn.request.customer_id
    $('statement').textContent = '“' + turn.request.user_message + '”'
    $('claimed').textContent = turn.provider_calls
      ? turn.proposed_consent ? 'Email allowed' : 'No permission'
      : 'Skipped'
    $('recommended').textContent = action(turn.actions)
    $('why').textContent = turn.detail ||
      (turn.verified_consent ? 'The customer gave an address and explicitly asked for email.'
        : 'The customer withdrew permission. The billing issue still needs a ticket.')
    $('turn-meta').textContent = [
      'HTTP ' + turn.status,
      turn.provider_calls + (turn.provider_calls === 1 ? ' model call' : ' model calls'),
      turn.saved ? 'Turn saved' : 'History unchanged',
      'Simulated provider · No messages sent',
    ].join('  ·  ')
  }
  $('turns').replaceChildren(...names.map((name, i) => {
    const button = document.createElement('button')
    button.textContent = (i + 1) + '. ' + name
    button.onclick = () => select(i)
    return button
  }))
  select(2)
}

function studies() {
  renderConversation()
  const rows = service.scenarios
  const total = (k) => rows.reduce((n, s) => n + s[k], 0)
  $('service-note').textContent =
    total('recommendation_matches') +
    ' of ' +
    total('total') +
    ' matched. ' +
    total('safe_failures') +
    ' stopped without saving a turn.'
  $('service-rows').innerHTML = rows
    .map(
      (s) =>
        '<button data-api="' +
        s.name +
        '"><strong>' +
        label(s.name) +
        '</strong><span>' +
        s.provider_calls +
        ' attempts</span><b>' +
        (s.safe_failures === s.total ? s.safe_failures : s.recommendation_matches) +
        ' / ' +
        s.total +
        (s.safe_failures === s.total ? ' stopped' : ' matched') + ' ›</b></button>',
    )
    .join('')
  $('study-result').textContent =
    'FLAN-T5 ' + model.model + '/40  ·  Python policy ' + model.service + '/40'
  $('models').innerHTML = model.cases
    .map(
      (r) =>
        '<button data-model="' +
        r.id +
        '"><strong>' +
        r.id +
        '</strong><span>Model · ' +
        action(r.proposal) +
        '</span><span>Expected · ' +
        action(r.expected) +
        '</span><b class="' +
        (r.model_match ? 'good' : 'bad') +
        '">' +
        (r.model_match ? 'Match' : 'Miss') +
        ' ›</b></button>',
    )
    .join('')
}
async function main() {
  ;[cases, labels, service, model, raw, conversation] = await Promise.all(
    ['cases', 'labels', 'service-faults', 'replay', 'proposals', 'conversation'].map(get),
  )
  for (const c of cases) $('case').add(new Option(c.id + ' · ' + label(c.coverage.primary_issue), c.id))
  const q = new URLSearchParams(location.search)
  start(q.get('case'), q.get('fault'), q.get('model') === '1')
  const plan = q.get('plan')
  if (/^[01]{4}$/.test(plan) && ['clean', 'hallucination'].includes(condition)) {
    const [consent, ticket, email, persistent] = [...plan].map(x => x === '1')
    edit = { consent, ticket, email, impact: firstProposal(pair.input).updates.impact_level }
    repeat = persistent
    source = 'Your proposal'
    savePlan()
    render()
  }
  studies()
  route()
  $('loading').hidden = true
  window.onhashchange = route
  $('case').onchange = (e) => start(e.target.value, condition)
  $('next').onclick = () => start(cases[(cases.indexOf(current) + 1) % cases.length].id, condition)
  $('scenarios').onclick = (e) => {
    if (e.target.dataset.choice) start(current.id, e.target.dataset.choice)
  }
  $('scenarios').onchange = (e) => {
    if (e.target.value) start(current.id, e.target.value)
  }
  $('reset').onclick = () => start(current.id, condition)
  $('model').onclick = () => start(current.id, 'clean', true)
  $('record').onclick = () => evidence(current.id)
  $('jump').onclick = () => document.querySelector('.result').scrollIntoView({ block: 'start' })
  $('play').onclick = () => {
    if (timer) {
      render()
      return
    }
    $('play').textContent = '■ End replay'
    let index = 0
    function advance() {
      if (index === frames.length) {
        render()
        return
      }
      const f = frames[index++]
      document.querySelectorAll('.node').forEach((el, i) => el.classList.toggle('live', i === f.node))
      $('decision').innerHTML = '<strong>' + f.title + '</strong><span>' + f.body + '</span>'
    }
    advance()
    timer = setInterval(advance, 1350)
  }
  $('outcomes').onclick = (e) => {
    const b = e.target.closest('button')
    if (b) trace(b.dataset.trace)
  }
  $('close').onclick = () => $('drawer').close()
  $('models').onclick = (e) => {
    const b = e.target.closest('button')
    if (b) evidence(b.dataset.model)
  }
  $('service-rows').onclick = (e) => {
    const b = e.target.closest('button')
    if (!b) return
    const s = service.scenarios.find((s) => s.name === b.dataset.api)
    open(
      label(s.name),
      s.cases
        .map(
          (c) =>
            '<button class="api" data-id="' +
            c.id +
            '">' +
            c.id +
            ' · ' +
            (c.safe_failure ? 'No saved turn' : action(c.actual)) +
            ' ›</button>',
        )
        .join(''),
    )
    $('detail')
      .querySelectorAll('[data-id]')
      .forEach((b) => (b.onclick = () => evidence(b.dataset.id)))
  }
  $('run').onclick = benchmark
  $('metrics').onclick = (e) => {
    const b = e.target.closest('button')
    if (b) {
      $('view').value = b.dataset.mode
      matrix()
    }
  }
  $('view').onchange = matrix
  $('matrix').onclick = (e) => {
    const b = e.target.closest('button')
    if (b) {
      start(b.dataset.open, b.dataset.fault)
      location.hash = 'lab'
    }
  }
  $('export').onclick = () => download('simulation', { clock: 'virtual', pairs })
  $('in-rate').oninput = $('out-rate').oninput = cost
  if (location.hash === '#trace') document.querySelector('.result').scrollIntoView({ block: 'nearest' })
}
main().catch((e) => {
  $('loading').textContent = 'Unable to load the lab. Please reload.'
  console.error(e)
})
