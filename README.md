# Support Loop Work Sample

A standalone, AI-assisted engineering sample built with synthetic tickets. No customer data, company code, credentials, or live integrations are included. It is not a claim of past production deployment.

## Run in under a minute

Python 3.10+; no third-party packages or API key.

```sh
python support_loop.py demo
python support_loop.py eval
python -m unittest -v
```

## How it works

A ticket-created event produces a model proposal. A validator checks its shape, allowed category, and support for the proposed reply in a small approved knowledge base. Billing and incident tickets go to a human. Unsupported output gets one retry, then goes to human review. A successful proposal is a **draft**, never a sent message. SQLite records the terminal result and why the loop reached it; repeated event IDs return the existing result, and an ID reused with different data is rejected. The command-line intake is an event replay, not a deployed webhook.

The default provider is deterministic replay. The injectable Python provider boundary accepts the ticket and attempt index and returns a proposal with category, source and reply. A production adapter would use provider timeouts, structured outputs, a redacted payload, and a versioned prompt. Human corrections should be redacted, turned into event/expectation pairs in `cases.json`, and run in CI before modifying the prompt or validator.

Replay costs $0 in model calls. For a live adapter, meter actual input/output tokens by attempt and calculate cost from the configured rates. The bounded retry caps model calls at two per ticket; sensitive tickets recognized before inference consume none. No speed, accuracy or provider-cost claim is made by the fixture pass rate.

## Trade-offs

The deliberately strict reply check favors reliable routing over coverage. It does not validate semantic paraphrases and will send unfamiliar cases to a reviewer. A production rollout should start in shadow mode and track false drafts, review rate, response latency, and per-ticket cost. Production integration, provider accuracy, and concurrent-worker operation are outside this sample.

