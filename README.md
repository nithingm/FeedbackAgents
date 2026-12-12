# FeedbackAgents

Can a support assistant open the right ticket without emailing someone who opted out? [Follow one billing dispute through four API requests](https://nithingm.github.io/FeedbackAgents/#service). The same model proposal goes from allowed to blocked when the customer changes their mind.

**[Try the decision lab](https://nithingm.github.io/FeedbackAgents/)** · [Duplicate ticket](https://nithingm.github.io/FeedbackAgents/?fault=lost_ack&case=F001) · [Model output](https://nithingm.github.io/FeedbackAgents/?case=F002&model=1) · [Benchmark](https://nithingm.github.io/FeedbackAgents/#bench)

The customer says **“Do not email me.”** The planner claims permission. [Make the error persist](https://nithingm.github.io/FeedbackAgents/?case=F001&fault=hallucination&plan=1111), then change the proposal. The URL preserves your experiment. Click a policy to inspect its calls and download its trace.

![An editable support record with three policies side by side](docs/lab/preview.png)

| Experiment | Result | What was tested |
| --- | --- | --- |
| [400 synthetic tasks per policy](docs/lab/results.json) | 23% single pass → 53% retries → 90% guarded | Review and deduplication eliminated 84 extra actions. The guarded policy used 960 calls vs 400. |
| [320 service tests](https://nithingm.github.io/FeedbackAgents/#service) | 240 matches, 80 failed without saving a turn | Real Python parser and policy with an in-memory provider and sessions |
| [40 recorded cases](https://nithingm.github.io/FeedbackAgents/#study) | 16 model matches, 40 policy matches | FLAN-T5-small selected tools. Python recomputed actions using supplied customer facts. |

The browser simulates tools and timing. It sends no email. Its 360 passes include 40 correctly held conflicts. Sustained outages count as failures. Edited proposals are separate from the frozen benchmark.

[Protocol and limits](lab/README.md) · [Consent rules](docs/lab/service.md) · [API setup](docs/TURN_ENGINE.md) · [CI](https://github.com/nithingm/FeedbackAgents/actions/workflows/reliability.yml)

## Reproduce the results

For the dashboard alone, run `python -m http.server 8080 --bind 127.0.0.1 --directory docs` and open http://127.0.0.1:8080/. The following checks use Node 24 and a clean Python 3.11 virtual environment.

```sh
node --test lab_tests/*.test.mjs
node lab/bench.mjs
python -m pip install -r requirements.txt
python -m pytest -p lab.offline
python -m lab.replay
python -m lab.service_faults
python -m lab.conversation
python -m pip install playwright==1.64.1
python -m playwright install chromium
python lab/browser.py
```

## License

Proprietary - ACME Corporation
