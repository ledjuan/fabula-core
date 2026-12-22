<p align="center"><img src="media/hero.svg" width="100%" alt="FABULA CORE. A result is not proof. A failed candidate is rejected; a corrected candidate is verified."></p>

# FABULA CORE

A small, provider-neutral Python workflow engine for work that needs evidence, not just a declaration of completion. **v0.1.1 preview**. Previously released as ORZZ Core Community Edition v0.1.0; this is the same public project with a new name. The older tag is preserved. New imports and CLI commands use `fabula_core`.

Build a task graph, register a producer and separate reviewers, declare measurable requirements, and inspect the resulting evidence. If a candidate fails, the engine passes feedback to the producer and retries within a configured limit. Incomplete dependencies block downstream work. An optional human approval gate binds approval to the exact candidate and workflow context.

This independent codebase contains no private ORZZ Brain, production assets, private plugin catalog, learned memory, credentials, or customer data. It is not a replacement for those systems. No affiliation or endorsement by a model provider is implied.

## Quick start (Python 3.10+)

Clone the repository, enter its root and run:

```sh
python3 -m fabula_core examples/workflow.json
python3 -m unittest discover -s tests -v
```

The example requires no API key, network, package install or paid inference. Its data is synthetic, and the two reviewers are simple rule-based Python fixtures, not AI models. On Windows, use `py -3` if `python3` is unavailable.

Expected behavior: the first `scene` candidate fails three checks and both reviews, the second passes, and the dependent summary runs. The JSON report includes each attempt's checksum, check outcomes (including expected and observed equality values) and review observations. Change the expected color to green in a **copy** of the manifest; the demo producer still emits blue and the workflow fails without releasing the dependent task.

Return codes: 0 complete, 2 blocked/failed/awaiting approval, 1 invalid configuration. A report contains the final candidate and equality check values for debugging; it is not automatically public or secure storage.

### Approval example

```sh
python3 -m fabula_core examples/approval.json
```

Expect exit code 2 and `awaiting_approval`, even if all checks pass. Inspect the artifact, then pass the exact `candidate_sha256` for `scene` only if you approve it:

```sh
python3 -m fabula_core examples/approval.json --approve scene=YOUR_CANDIDATE_SHA256
```

The CLI replays the whole workflow on this invocation; no snapshots or resume are implemented. An approval therefore works only when replay produces precisely the same candidate and context. Use pure deterministic adapters, never replay a side-effecting or billable adapter without separate authorization. A changed artifact, context or manifest invalidates the approval. This is **content binding, not authentication**. The caller must enforce human identity and authorization; invoking this demo with an arbitrary digest does not prove a human approved anything.

## Reuse the modules

| Module | Responsibility |
|---|---|
| `contracts.py` | Immutable producer/reviewer requests, verdict and canonical JSON checksum |
| `manifest.py` | Strict manifest validation; dependency order and cycle rejection |
| `checks.py` | Deterministic field requirements: equals, present, nonempty |
| `engine.py` | Explicit adapter registry, bounded corrections, veto and approval gates |
| `demo.py` | Replaceable offline fixture adapters and synthetic data |

Use the library via `fabula_core.Registry` and `fabula_core.run(manifest, registry, approvals)`. Register your own trusted adapters implementing `produce(request)` and `review(request)`; a manifest references registered IDs, never import paths. Each reviewer receives the same frozen JSON candidate and context without another reviewer's verdict. See [adapter tutorial](docs/adapters.md) and the [pocket example](examples/custom_workflow.py). Execute `python3 -m fabula_core examples/inventory.json` to reuse the very same fixture adapters for an unrelated inventory task containing a deliberately incorrect first candidate. The workflow JSON alone changes.

## Boundaries and roadmap

- No cloud provider, LLM endpoint, shell execution, paid API, telemetry, database, monetary/token budget enforcement, or automatic publishing is included. External adapters are trusted code; **this is not a sandbox**.
- Checks verify the declared JSON requirements, not truth in the physical world. A hash identifies content, not authenticity, author identity, or correctness. Separate IDs/instances and withheld peer verdicts do not guarantee genuine reviewer independence.
- The demo is a controlled functional example, not a benchmark of AI performance. There is no claim of production readiness or real-world adoption.
- Future contributions: optional provider adapters with caller-controlled credentials and limits, pluggable checks, richer artifacts and persistent run records. The engine is intentionally small.

License: [MIT](LICENSE). Contributions are welcome; see [CONTRIBUTING](CONTRIBUTING.md) and [SECURITY](SECURITY.md). Italian overview: [README.it.md](README.it.md).
