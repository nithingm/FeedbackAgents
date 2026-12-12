// Export the relative virtual clock anchored at download time. No customer fields.
const hex = n=> Array.from(crypto.getRandomValues(new Uint8Array(n)), v=>v.toString(16).padStart(2,'0')).join('')
const attr = (key,x)=>({key,value:{stringValue:String(x)}})
export function otlp(pair,mode) {
  const traceId=hex(16),root=hex(8),run=pair[mode]
  const start=BigInt(Date.now()-Math.ceil(run.elapsedMs))*1000000n
  const span=(name,t,ms,attributes,failed)=>({traceId,spanId:hex(8),name,kind:1,
    startTimeUnixNano:String(start+BigInt(Math.round(t*1e6))),
    endTimeUnixNano:String(start+BigInt(Math.round((t+ms)*1e6))),
    attributes,status:{code:failed?2:1}})
  const parent={...span('feedback.run',0,run.elapsedMs,[attr('scenario',pair.input.fault),
    attr('mode',mode),attr('clock','simulated'),attr('outcome',run.outcome)],!run.pass),spanId:root}
  const children=run.events.map(e=>({...span(e.name,e.startMs,e.durationMs,
    [attr('agent',e.agent),attr('result',e.status)],e.status==='error'),parentSpanId:root}))
  return {resourceSpans:[{resource:{attributes:[attr('service.name','feedbackagents-lab')]},
    scopeSpans:[{scope:{name:'reliability.simulator'},spans:[parent,...children]}]}]}
}
