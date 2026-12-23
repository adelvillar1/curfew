# Model-fit review — Curfew v2 (wwjd, 2026-12-22)

**Plan:** `2026-12-22-curfew-rewrite.md` · **Spec:** `2026-12-22-curfew-rewrite-spec.md`
**Tool:** `what_would_jev_do` (wwjd plugin, `~/Projects/dsh-salvage/plugins/what-would-jev-do/server.mjs`)

## How it was run

- The Hermes MCP server for `wwjd` had no `OPENCODE_GO_API_KEY`, so it could validate but not run. The
  same plugin server was driven directly over stdio with the key loaded from `~/.hermes/.env` (never
  printed). Framing worked on that path.
- **Call 1 — atomize:** project brief, `strategy: "atomize"`, `execute: false`. Result: **partial**,
  split into **12 atoms**, Route table below.
- **Call 2 — real samples:** 11 measured decisions from this Mac, 21 heads (a Choice plus a companion
  Noul per atom, plus one standalone Noul), `execute: true`. Result table below.
- **Call 3 — clarified criteria:** re-asked `disk_temp_verdict` with an explicit precedence rule
  (temp root + >48 h + no owner → Clear now beats Regenerable). Result: `clear_now` 1.00, noul 0.96.

## Atomization and routing (wwjd Route → reviewed routing)

| # | Atom | wwjd route | Reviewed routing for Curfew v2 |
| --- | --- | --- | --- |
| 1 | Process classification: orphan candidate / launchd service / app-owned / session-owned / protected / review | **Jev** | **Code rules** (launchd membership, ppid/start-time, bundle ancestor, witness, ports, protected paths). Jev shadow only for ambiguous review cases after labels. |
| 2 | Review warnings: public bind, root, high RSS, long uptime, temp cwd/exe, deleted binary, DYLD_*, no supervisor, parent exited, name mismatch | **Code (rules)**; thresholds maybe typed | **Code**; thresholds are config, not model judgments. |
| 3 | Origin attribution: observed / logged / inferred / unknown | **Jev** | **Code evidence precedence** (witness chain > session log/path/cwd/time > pattern/time > unknown). Jev shadow only when inferred/unknown. |
| 4 | Why-it-exists source: launchd / shell / ssh / cron / supervisor / init / unknown | **Jev** | **Code taxonomy** + launchd plist/`launchctl` facts. Jev shadow only when the chain is cut and nothing explains it. |
| 5 | Residue verdict: Clear now / Regenerable / Needs review / Keep | **GLiDE** | **Code rules** with explicit precedence. No GLiDE in v1. Jev shadow only for ambiguous unlabeled caches. |
| 6 | Group sweep plan; reversible vs permanent | none (Jev rules) | **Code** (aggregation + safety rules). |
| 7 | App uninstall eligibility: normal / running / system / package-manager | **Jev** | **Code facts** (running pids, `/System`, `/opt/homebrew/Caskroom`, Hermes/Curfew). |
| 8 | App residue match strength: certain vs possible | **Jev** | **Code** (bundle-id/exact path vs display-name-only → `certain: false`). |
| 9 | App last-used: Spotlight date or "Never" | none | **Code** (`mdls`; null → Never, never guessed). |
| 10 | Priority / "Start here" ranking | none (Jev rules) | **Code formula** (safe bytes, age, review risk); Jev tie-break shadow only. |
| 11 | Session/harness detection + child assignment | **GLiDE** + ambiguous-child Noul | **Code** store/process signatures + witness ancestry; Jev shadow only for ambiguous child ownership. No GLiDE. |
| 12 | UI drilldown relevance / child breakdown / empty-error states | **GLiDE** | **Code** aggregation/sort + approved design; empty/error states are exact conditions. |

**Framer verdict:** `partial` — typed decisions exist, but most are closed-set labels over facts code
already measured. `Left for you` (code/agent): warning flags, sweep grouping/reversibility, last-used,
priority, session tree assembly, empty/error states.

## Jev answers on measured samples

| Head | Jev answer (confidence) | Companion Noul | Expected by rules | Verdict |
| --- | --- | --- | --- | --- |
| `proc_omp_class` | `review` (0.99) | yes 0.65 [confirm] | review (daemon-like helper, ppid 1, not launchd, session live) | agrees; coverage uncertain |
| `proc_tail_class` | `orphan_candidate` (1.00) | yes 0.97 [act] | orphan candidate (witness root exited, no port, no open files) | agrees |
| `disk_uv_verdict` | `regenerable` (1.00) | yes 0.98 [act] | regenerable | agrees |
| `disk_temp_verdict` | `regenerable` (0.65) | yes 0.97 [act] | **clear_now** (temp scratch >48 h, no owner) | **disagrees** — overlapping criteria; with explicit precedence re-ask → `clear_now` 1.00, noul 0.96 |
| `app_blender_eligibility` | `normal_uninstall` (1.00) | yes 0.51 [confirm] | normal (not running, not system, not package-managed) | agrees; coverage uncertain |
| `app_firefox_eligibility` | `refuse_running` (1.00) | yes 0.88 [act] | refuse — running | agrees |
| `origin_witness` | `observed` (1.00) | yes 0.65 [confirm] | observed (witness sampled ppid while root live) | agrees; coverage uncertain |
| `why_source` | `shell` (1.00) | yes 0.50 [confirm] | shell (launchd → zsh → node) | agrees; coverage uncertain |
| `residue_match` | `possible` (0.96) | yes 0.93 [act] | possible (name-only match) | agrees |
| `harness_type` | `omp` (1.00) | yes 0.85 [act] | omp | agrees |
| `child_owned` | noul yes 0.82 [act] | — | witness supports child of ended session root | agrees |

**Choices: 10/11 matched the rules; 1 mismatch explained by overlapping criteria and fixed by an explicit
precedence rule.** Companion Nouls ranged 0.50–0.98 while several Choices reported 1.00 — a Choice's
`confidence` is a normalized distribution statistic, not a probability, and does not establish that the
input fits the taxonomy. The docs' warning is confirmed on this data.

## Review

1. **Rules-first is confirmed.** Every core verdict, eligibility check, attribution, source label,
   ranking and match strength is a deterministic lookup or measurement over facts Curfew already has.
   Routing them to Jev/GLiDE would add latency, a network dependency and calibration debt for no gain.
2. **Criteria overlap is a policy bug, not a model bug.** The temp-scratch mismatch came from
   `clear_now` and `regenerable` both describing a rebuildable scratch cache. Code precedence
   (`Clear now` over `Regenerable` for temp roots >48 h) and mutually exclusive criteria fix it; the
   clarified re-ask agreed 1.00.
3. **Companion Nouls expose taxonomy fit.** Low Nouls (0.50–0.65) beside high Choices mean "the model
   picked an option but is not sure the list covers this input". Any Jev gate would require both a
   `probabilities[choice]` threshold and a companion-Noul floor, fitted locally — never Choice
   `confidence` alone.
4. **Where Jev could help (advisory only):** ambiguous process review (daemon-like helper with mixed
   evidence), origin when only `inferred`/`unknown`, why-source when the chain is cut, unlabeled cache
   buckets, priority tie-breaks, ambiguous child ownership. None of these may authorize a delete, reap
   or uninstall.
5. **Not used in v1:** GLiDE (not configured; a second decision model for labels code can compute),
   GLiNER (free-text session logs only, never paths), embeddings (no semantic retrieval in v1).
6. **Agent work:** plan/UI design, code review, building the calibration corpus, policy decisions and
   documentation.

## Decision

- **v1:** all verdicts, eligibility, attribution, source, ranking and warnings are code rules; no
  network calls at runtime.
- **Optional shadow mode (behind a flag, off by default):** Jev heads for the ambiguous cases above,
  logging comparisons against code; no action authority.
- **Before serving any Jev head:** collect labelled outcomes from the journal and owner decisions
  (target 200+ rows per head), measure agreement/coverage, fit thresholds on the local data, shadow
  first, then serve only if it beats the rules. Re-fit on any Jev model bump.
