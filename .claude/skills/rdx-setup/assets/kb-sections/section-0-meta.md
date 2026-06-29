# RDX Rust KB: meta-model and authoring layers (reference)

> Reference material, NOT always-on agent context. The implementation agent does
> not load this file; it loads section-4-core.md (the 18 CORE rules) and
> section-5-router.md. This file documents the audience layers, the normative
> rule format, and the evidence model so a builder or reviewer can interpret and
> extend the KB.
>
> Provenance note: the `Sources:` IDs on each rule (e.g. `RUST-AGENT-002`,
> `RUST-OWN-001`) point into the private extraction/audit the KB was distilled
> from; they are not resolvable within this repository.

# Rust knowledge base for BMAD implementation agents


## 1. Audience layers

The final knowledge base remains one file, but its sections have distinct audiences and loading behavior.

| Layer | Audience | Loading behavior | Content boundary |
|---|---|---|---|
| Always-on core | Rust implementation agent | Loaded for every Rust implementation story | Compact architectural principles only; no tool-specific cookbook or version-sensitive recipes. |
| Risk router | Builder/router and implementation agent | Loaded before selecting conditional packs | Positive triggers, negative triggers, minimum pack, escalation triggers, and validation family. |
| Conditional risk packs | Implementation agent plus specialist reviewers when triggered | Loaded only when story, manifest, or diff signals match | Normative rules for async, unsafe, FFI, macros, public API, Cargo, data/security/I/O, DB/distributed, operations, and performance/portability. |
| Reference recipes | Implementation agent on demand | Loaded for specific diagnostics, APIs, or optimization tasks | Non-normative techniques, tool invocations, version assumptions, and narrow compiler/API recipes. |
| Builder/evaluator governance | Builder, evaluator, workflow owner | Not loaded as implementation-agent behavior by default | Protected artifacts, approval trails, required reads, transcript grading, role ownership, and behavior evals. |

Audience boundaries:

- Implementation agents get section `4` always, use section `5` to choose conditional packs, load section `6` only for matched triggers, and consult section `7` only for narrow diagnostics or techniques.
- Builder/router decisions select packs and escalation paths; they are not extra Rust coding obligations unless a story explicitly assigns that workflow role.
- Evaluator/governance rules control protected artifacts, approvals, transcript review, and behavior evaluation; they must not be rewritten as implementation-agent Rust rules.


## 2. Normative rule format

Normative rules use this shape:

```markdown
### <STABLE-ID> — <Title>

- **Layer:** CORE | RISK_PACK | GOVERNANCE
- **Importance:** CORE | COMMON | CONDITIONAL | ADVANCED | HIGH_ASSURANCE
- **Trigger:** <activation condition; CORE uses Always>
- **Risk:** <failure mode prevented>
- **Rule:** <one main requirement>
- **Required reasoning:** <what the agent must determine before acting>
- **Validation:** <how compliance is checked>
- **Exceptions:** <narrow justified exceptions>
- **Sources:** <old IDs and verified primary sources when needed>
```

`Layer` controls loading. `Importance` is the priority of a rule after its layer has been activated, not a separate loading mechanism. A rule is always-on only when `Layer: CORE` and `Trigger: Always`; `Importance: CORE` inside a risk pack means "minimum rule for that triggered pack" and must not be promoted into global behavior.

Stable ID namespaces and aliases:

- Active IDs are the heading IDs in this file. 
- IDs use these namespaces:

| Namespace | Owner |
|---|---|
| `CORE-###` | Always-on implementation rules in section `4`. |
| `RP-<PACK>-###` | Conditional risk-pack rules in section `6`, where `<PACK>` is one of `ASYNC`, `UNSAFE`, `FFI`, `MACRO`, `API`, `CARGO`, `TEST`, `DATA`, `SEC`, `IO`, `DB`, `TIME`, `OPS`, or `PERF`. |
| `REC-<DOMAIN>-###` | Reference recipes in section `7`; recipes are not normative unless an active rule or story contract calls for them. |
| `GOV-###` | Builder/evaluator governance rules in section `8`. |


Recipe entries use this shape:

```markdown
### <RECIPE-ID> — <Title>

- **Use when:** ...
- **Technique:** ...
- **Do not infer:** ...
- **Version assumptions:** ...
- **Related rules:** ...
```

## 3. Knowledge boundaries and evidence model

Boundary between normative rules and recipes:

- Use a normative rule only for a durable failure mechanism that an implementation agent must reason about after the rule's layer and trigger are active.
- Use a recipe for diagnostic-specific compiler repairs, API incantations, tool flags, version-specific workarounds, and local optimization techniques.
- A normative rule may reference a recipe as optional support, but the recipe must not create a new obligation unless a story contract or active rule calls for it.
- If an old rule mixes a principle with concrete techniques, keep the principle in the canonical rule and park the techniques in section `7` for later recipe migration.
- If a workaround depends on a crate/tool version or a generator bug, keep it out of normative rules until a primary source or local reproduction proves the exact trigger.

Boundary between correctness and performance:

- Correctness rules protect observable behavior, safety, lifecycle, data integrity, compatibility, or trust-boundary contracts; they must not be justified primarily by speed, allocation count, binary size, or compile time.
- Performance rules and recipes require an explicit target, baseline, bottleneck, or resource budget; they must not weaken correctness, validation strength, public contracts, or error semantics to make a metric improve.
- When a change affects both correctness and performance, keep the correctness invariant in the owning core or risk-pack rule and place the performance tradeoff in `6.11` or section `7`.
- Optimization techniques are not substitutes for acceptance criteria, bug reproduction, safety arguments, or boundary validation.

Boundary between language/tool contracts and project policy:

- Use language/tool contract wording only for behavior guaranteed by Rust, Cargo, rustdoc, a target, or a dependency version that has been checked for the relevant context.
- Use project-policy wording for choices such as MSRV, lockfile ownership, lint severity, dependency-source restrictions, public stability promises, docs.rs expectations, release/yank process, production observability, and approval trails.
- If a rule depends on both, state both evidence classes separately so a reviewer can tell what would still be true in another Rust project.
- Do not turn `pub`, duplicate resolved versions, native `links`, `+ Send`, docs.rs, SemVer, yank, or production operations into global requirements without the matching router trigger and policy source.

Boundary between implementation behavior and validation evidence:

- `Rule` and `Required reasoning` define what the implementation agent must do after the layer and trigger are active; `Validation` defines the evidence that lets review judge whether that behavior happened.
- Validation evidence is selected from the story contract, repository harness, active risk packs, and observed failure mode. It is not an independent loading trigger and must not turn advanced tools, release gates, transcript review, or governance artifacts into always-on coding behavior.
- A tool result is evidence only for the property the tool can exercise in the checked configuration. Do not describe compile, Miri, Loom, sanitizer, fuzz, benchmark, docs, or graph output as proof of broader semantic correctness, soundness, security, SemVer compatibility, or performance.
- Evidence records should preserve command outcomes, baseline failures, assumptions, tool/version context, and skipped checks with reasons, while redacting secrets and raw sensitive data from shared surfaces.
- Governance evidence such as approvals, protected-artifact trails, transcript grading, and behavior evals belongs in section `8`; implementation rules may point to that evidence boundary but must not require the implementation agent to act as evaluator by default.

Caveat normalization:

- State general caveats once at the owning layer, then keep individual rules focused on their specific exception or risk.
- Prefer a short cross-reference over repeating long "not active unless triggered" caveats inside every pack or recipe. Section `1` owns audience/loading behavior, section `5` owns positive and negative triggers, section `6` owns pack-specific rules, section `7` owns narrow techniques, and section `8` owns governance.
- Keep meaningful exceptions close to the rule that needs them, especially prototype/private-application mode, locally proven invariants, policy-approved release actions, target/toolchain assumptions, and explicit resource budgets.
- When an exception is only a restatement of an already-owned boundary such as "not always-on", "not proof", "not a recipe", or "not a migration", use a short cross-reference instead of duplicating the caveat.
