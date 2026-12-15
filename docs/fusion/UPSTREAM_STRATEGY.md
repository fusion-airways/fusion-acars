# Keeping the Fusion fork compatible

## Observed on 14 December 2026

GitHub reports [Fusion](https://github.com/fusion-airways/fusion-acars) as an organization
fork of [PAC](https://github.com/joemcf09/pac-acars). Both default branches were
`main` at `32971d592e68dd0292154ba0f96826b998ee654d`. This is the initial common
ancestor for review. Neither the fork relationship nor either remote branch changed.
See the [Phase 0 evidence](PHASE_0_ASSESSMENT.md).

## Recommended intake procedure

1. Before each work package and when a relevant upstream fix lands, verify the
   checkout, clean state, branch tracking, owner and URLs. Keep the GitHub fork and
   its history. Use Fusion as the only publication target. Never repoint origin at PAC.
2. Fetch without integrating. Verify default branches before using these examples.

   ```sh
   git status --short --branch
   git remote -v
   git ls-remote --symref origin HEAD
   git ls-remote --symref upstream HEAD
   git fetch origin
   git fetch --no-tags upstream
   git rev-list --left-right --count origin/main...upstream/main
   git log --left-right --cherry-mark --oneline origin/main...upstream/main
   git diff --stat origin/main...upstream/main
   git diff --stat upstream/main...origin/main
   ```

   The counts are Fusion-only then PAC-only commits. The two diffs show each side
   since the merge base. Compare endpoint trees as well. A backport can be equivalent
   despite different hashes. Treat unexpected branch movement or dirty state as a
   reason to investigate before proceeding. Only fast-forward local main to origin/main
   when authorized and clean. Never synchronize Fusion main directly to upstream.
3. Review accepted upstream main changes by commit, prerequisites, migrations,
   data writes, desktop/API versions, configuration defaults, assets and tests.
   For each reviewed range record source SHA, disposition (take, adapt, defer,
   reject), reason, dependencies, Fusion SHA and evidence in the change record.
   Open PRs remain proposals. No automatic merge or cherry-pick.
4. For approved work, branch from verified Fusion main. A self-contained accepted
   fix can be backported with provenance (`git cherry-pick -x` on the review
   branch after approval). For mixed commits port only the agreed behavior,
   credit the original commit, and preserve both regression cases. Stop and review
   conflicts by behavior. Never choose a whole side to resolve mixed business logic.
5. Compare before and after in independent temporary environments. Exercise both
   empty creation and synthetic upgrades twice, schema integrity, access, concurrent
   reservations, cancellation, filing retries, utilization and ledger totals. Include
   both CI groups, browser/client checks and the relevant domain tests. Inspect
   identity, defaults and outbound destinations. Record new failures separately
   from known baseline issues. Obtain approval for publication and owner review
   before integration. Plan rollback using a reviewed revert and a verified,
   compatible data recovery plan for schema changes. Never rewrite shared history.

## Review boundaries

| Expected overlap | Review by behavior |
|---|---|
| High | Recorder and telemetry in `tracker.FlightRecorder` and `sim_sources.Telemetry`, runway analysis in `analysis.analyze_landing`, session handling in `auth.gatekeeper`, bundle delivery in `app_bundle.source`. Recheck identity literals and client compatibility even for shared fixes. |
| Mixed | `app.prepare_database`, `commit_booking`, `file_pirep`, `va.apply_airframe_movement`, `shop.reposition`, `system_flights.migrate`, `company.operating_rows` and `heavy_check.tick`. Preserve atomicity, identifiers and accounting while checking fleet and passenger policy. |
| High divergence | `va.migrate`, `next_pilot_id`, `hubs.CORE`, `data/{fleet,routes,missions,partners}.json`, `dispatch.generate`, `cargo_orders.tick`, `cargo_network.record_flight`, `economics.flight_economics`, brand assets, mail, client editions and deploy targets. Review each hunk against Fusion requirements. |

Keep operator choices near existing settings, reference loaders and narrowly
scoped presentation code. Keep cosmetic changes separate from transaction and
schema work. Preserve upstream test fixtures for inherited behavior. Propose generic
fixes upstream only with separate authorization and without Fusion data or policy.

## Constraint from the living airline proposal

[PAC issue 173](https://github.com/joemcf09/pac-acars/issues/173) was open at
review. Existing system ferry records and analytics are useful precedents. They
do not establish a scheduled automatic operator. For any future proposal, review
tail identity, dated service ownership, human priority, shared claims, separate
machine records, real-time progress, internal-only messages and exactly-once
financial and maintenance reconciliation together. Do not reserve a synthetic
pilot ID or create speculative services now.
