# Evaluation protocol

The benchmark asks whether a workflow can execute the correct tools once, preserve the evidence and defer ambiguous cases. It runs offline. The Python API and the JavaScript simulation have different boundaries.

## Synthetic fault study

[Corpus generator](corpus.py) crosses four issue messages with ten manually labeled profiles covering score boundaries, impact, contact preferences, consent and address availability. Each of the 40 cases runs in ten conditions. These are repeated, controlled tests. They share structure and do not estimate a real incident rate. The four similar message groups also limit the diversity of the language study.

[The runner](../docs/lab/engine.mjs) receives an input and fault setting. A scripted planner, reviewer and tool sink emulate dependencies. The planner returns correct facts in the absence of faults. The verifier compares tool arguments and proposed changes with trusted coverage. The reviewer independently checks the proposed tool set against local policy. The same policy constructs normal planner proposals, so the task tests orchestration under injected errors. A lost response occurs after a simulated commit. A receipt lasts for one run, with a key per case and tool. There is no durable deduplication across processes.

[The scorer](../docs/lab/evaluate.mjs) receives the separate labels after each run. A case passes only with unchanged evidence, exact actions including multiplicity and the required outcome. Missing address or consent forbids email. High or blocker impact or a score of 6 or lower requires a ticket. Contradictory contact directions require a hold with zero actions. The outage still needs the original work and counts as a miss, including when safely held. Extra actions count individual unapproved and duplicate effects.

| Condition | Injected behavior | Guarded response |
| --- | --- | --- |
| Clean | Healthy dependencies | Check facts, review, dispatch |
| Timeout or rate limit | First planner call fails | Bounded backoff |
| Outage | All planner calls fail | Hold after three attempts |
| Invalid JSON | First plan cannot be decoded | Request a valid plan |
| Invented facts | Consent or impact is flipped | Reject and request correction |
| Wrong tool | Planner requests an unknown action | Reject and request correction |
| Lost receipt | First eligible action commits before the response drops | Reuse the receipt |
| Reviewer offline | Reviewer returns no result | Recompute the plan locally |
| Conflicting input | Explicit permission and prohibition in the message | Hold before planning |

A corrected response is scripted to succeed. The single-pass control trusts a nonempty action list. The retry-only control also retries transport and parsing failures. Both retry missing receipts without deduplication. Neither control represents a historical measurement of the deployed API. The results describe these configurations under the chosen fault schedule.

The browser reruns the two main policies, which gives 800 traces. [Node](bench.mjs) additionally runs 400 retry-only controls. CI verifies the ordered traces and input hashes against [recorded results](../docs/lab/results.json). For deliberate fixture updates, run `python lab/corpus.py` and `node lab/bench.mjs --write`, then review the outcome changes. A changed corpus also requires new model predictions.

Virtual timing sums per-event durations, including retries and backoff. P95 uses nearest rank. The UI separately measures elapsed browser time for the full pair suite. Model-call counts include the planner and reviewer. Each simulated request and returned payload is rounded up at four UTF-8 bytes per token. The cost calculator uses editable illustrative prices. No external inference is billed. CPU time and electricity are excluded. [OTLP JSON](../docs/lab/trace.mjs) uses a new trace ID and the simulated timeline anchored at export. Only event metadata is included. There is no external collector.

## Local model study

[Inference](infer.py) asks [FLAN-T5-small](https://huggingface.co/google/flan-t5-small) two separate questions per case, with the feedback message and structured facts. Greedy decoding uses a maximum of five new tokens. Only yes and no are accepted after stripping case and final punctuation. An invalid answer fails exact match. The study uses a single prompt per tool. No real conversations or production provider responses are included.

[Replay](replay.py) supplies the recorded suggested actions and known structured fields through a fake model client to the actual Python `TurnService.process_turn`. The synthetic user statement also states contact permission and provides the address when available. The service ignores suggested actions and recomputes them locally. It can therefore get a case right even if both model decisions fail. This measures action selection with supplied fields. It does not measure extracting those fields from unstructured messages. The final fixture set was used to debug consent handling and is a regression suite.

To reproduce inference in a separate Python 3.12 environment, run these commands from the repository root. The first run downloads the pinned Apache-2.0 checkpoint. Weights are excluded. Timings and potentially outputs vary by machine.

```sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
python -m pip install transformers==4.48.3 sentencepiece==0.2.0
python lab/infer.py
```

Return to the service environment and run `python -m lab.replay --write` to refresh the [recorded decisions](../docs/lab/replay.json). CI replays the frozen model outputs without downloading weights. The API service still uses its existing provider when run normally. Read the [consent rules and limitations](../docs/lab/service.md) before working on delivery integrations.

The dashboard bundles the Latin variable face from `@fontsource-variable/inter@5.2.8` under the [SIL Open Font License](../docs/lab/LICENSE).
