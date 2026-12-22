# Extend without changing the engine

1. Define a finite task graph in JSON (schema version 1). Tasks must declare an ID, a producer ID, at least two distinct reviewer IDs, one or more measurable checks, and optional prerequisites, context, attempts (1–5) and approval.
2. Instantiate a new Registry and register independent trusted implementations by ID. The same adapter object cannot be registered twice. Reviewers receive identical frozen inputs and no peer decision. Actual organizational independence is outside the engine.
3. Produce an artifact that can be serialized as finite JSON. The context includes declared requirements, the task's context and artifacts from completed dependencies. Feedback contains failed-check and reviewer messages from the prior attempt.
4. Implement review adapters returning an explicit boolean and an observation using Verdict. An exception, false verdict or invalid verdict fails closed.
5. Call run; never release outputs from failed/blocked/awaiting_approval tasks. Approval is bound to the workflow hash, task ID, context, and artifact. A second run re-executes adapters; there is no persisted resume. Only replay pure deterministic adapters unless the caller separately authorizes repeated side effects/cost. The caller must separately authenticate and authorize the operator.
6. Reuse the registry for other manifests or replace actors while preserving contracts. See `examples/custom_workflow.py` for a completely different task and adapters.

Supported fields and types: `checks` each have `id`, a nonempty `path` of object keys, `op` (`equals`, `present` or `nonempty`) and `expected` only for equals. Equality compares canonical JSON (e.g. true is not 1). Arrays are not traversed by path. Nonempty accepts nonempty strings, objects, and lists. Unknown manifest fields, cycles, unknown actor IDs and duplicate task/check IDs are rejected before work.

## Trust assumptions
No process isolation or timeouts for trusted extension code. A malicious or hung adapter may misbehave. No execution of instructions from a manifest is provided by the engine; your adapter may introduce side effects, network calls, costs or privacy risks. Never load unknown modules or give an untrusted adapter credentials. Set limits and approval boundaries outside the library before adding model calls or tools. Reports include observed/expected equality values and final candidates; they should stay local unless intentionally reviewed and shared. Do not treat successful checks or checksums as proof of unverifiable external claims.
