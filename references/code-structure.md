# Code structure

Use this workflow for large files, oversized crates or modules, god modules, duplication, tangled dependencies, or cleanup requests.

## Start from responsibility, not line count

A 900-line parser with one coherent grammar may be healthier than five 180-line files connected by indirection. Line count is a prompt to inspect, not a reason to split.

Investigate:

- multiple unrelated responsibilities in one module
- functions mixing orchestration, I/O, validation, policy, and formatting
- repeated logic that can diverge
- dependency cycles or imports that cross intended boundaries
- `utils`, `helpers`, or `common` modules accumulating unrelated behavior
- long functions caused by many conceptual phases
- deep conditionals that encode a state machine implicitly
- abstractions with one implementation and no real boundary pressure
- wrappers whose only purpose is to rename another function
- repeated validation or derivation of the same data, including hand-written checks already guaranteed by a schema validator
- silent internal fallbacks or swallowed errors that hide broken invariants; validate at trust boundaries and express internal guarantees with types or assertions where appropriate
- parallel replacement implementations or compatibility parameters added only to avoid updating old callers; preserve compatibility when it is a real supported contract

## State, contracts, and dependency direction

For a full pass, or changes touching these boundaries:

- Identify the authoritative owner of state, events, configuration, and derived data. A cache or projection is legitimate when its derivation and invalidation are clear; competing writable authorities are a finding, not every duplicate representation.
- Check declared schema/API/protocol compatibility rules before changing a frozen contract. Require the repository's approval, versioning, and migration process; do not silently turn cleanup into a breaking change.
- Check the repository's architecture tests, import rules, or documented layering. Ensure new directories are covered by those checks; when no automation exists, inspect representative imports across the affected boundary.
- When removing a capability, remove obsolete configuration keys and consumers within the supported compatibility policy. Ensure new keys have readers and documented defaults or explicit required-value validation.

## Baseline first

Before structural changes, establish behavior with existing tests, a focused regression test, or a reproducible command. Refactoring without a baseline makes “cleanup” indistinguishable from accidental behavior change.

## Preferred refactoring order

1. Remove dead code and duplication with clear evidence.
2. Extract named local functions when they clarify phases without creating cross-file indirection.
3. Separate modules only when responsibilities or lifecycles are independently understandable.
4. Introduce interfaces/traits/protocols only when a real boundary needs them.
5. Move shared code only after two or more callers demonstrate stable shared behavior.
6. Re-run focused tests after each coherent step.

When a structural prerequisite enables a behavior change, separate the move/refactor from the behavior change into reviewable steps, and separate commits when appropriate. Align tests with the new responsibility boundaries when splitting modules; keep shared integration coverage where it still tests a cohesive workflow.

## Crate, package, and module splitting

Evaluate whether a crate, package, or module has grown too large or unfocused to maintain safely as a single unit:

- **Oversized unit**: high aggregate code size or file count, wide fan-in/fan-out, slow or unrelated rebuild/test cycles, or high review and navigation burden within one crate or module.
- **Mixed features**: one crate or module bundles multiple unrelated features, domains, or lifecycles (for example, a catch-all crate or directory combining orthogonal capabilities).

When splitting is justified:

1. **Split by feature or domain**: organize mixed responsibilities into cohesive submodules by feature first. Extract a separate crate or package only when independent build, dependency, visibility, or deployment boundaries justify the extra manifest and wiring. Avoid slicing purely by technical layer (`types`, `utils`, `helpers`, `misc`) when that scatters one feature across directories without reducing coupling.
2. **Keep the repository functional at every step**: perform the split incrementally in small, reviewable slices so each step leaves the repository buildable, testable, and runnable. Update workspace manifests (`Cargo.toml`, `package.json`, `pyproject.toml`, `go.mod`), module declarations, exports, and callers in lockstep with each moved unit. Never leave broken imports, half-migrated manifests, or disabled tests between steps.
3. **Validate continuously**: establish a behavioral baseline first, align unit and integration tests with the new module or crate boundaries as each unit moves, and run targeted build, typecheck, and test commands after every step followed by workspace-wide verification at the end.
4. **Extract shared code only under pressure**: move shared primitives into a common submodule or crate only when two or more split units genuinely depend on them, and keep the dependency graph acyclic.

Additional constraints:

- **Scope boundary**: do not opportunistically split unrelated crates or modules during a narrow bug fix or small feature change; perform crate/module splits when requested, during an explicit cleanup or structural pass, or when the split is a clear prerequisite for the task.
- **Compatibility and visibility**: preserve supported public APIs and contracts (for example, via re-exports or the repository's versioning/migration path) rather than silently breaking external callers, and tighten internal visibility (`pub(crate)`, internal packages) where appropriate.
- **Layering and cycles**: never introduce circular dependencies between crates or submodules; keep new paths covered by architecture tests, import rules, CI, and workspace configs.
- **Canonical docs and ownership**: update affected architecture docs, workspace/CI configs, and `.repo-steward.toml` source mappings when crate or module paths change.

## Anti-overengineering gate

Reject a proposed abstraction when all are true:

- only one implementation exists;
- the wrapper adds no invariant or boundary;
- call sites become harder to trace;
- the abstraction is justified only by hypothetical future needs.

Reject mechanical file, module, or crate splitting when the result increases navigation or build cost without reducing conceptual load.

## Size signals

Default investigation signals:

- source file around 600+ non-blank lines: inspect responsibilities
- source file around 1000+ non-blank lines: high-priority inspection
- function around 80+ lines: inspect phases and nesting
- module or crate around 3000+ non-blank lines or 15+ source files: inspect cohesion and feature boundaries
- module or crate around 6000+ non-blank lines or 30+ source files: high-priority inspection for feature-based splitting

These are not failures. Repository-specific conventions override them.
