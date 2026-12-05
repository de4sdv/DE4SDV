# Public deployment: model API and Ask-model viewer

## DE4SDV Experimental Read-Only Systems Modeling API

This directory contains the complete, reproducible deployment for serving the
validated DE4SDV full-model SysML v2 baseline through the standard Systems
Modeling REST/HTTP API at `https://sysml-api.de4sdv.org`.

See [ADR 0013](../docs/architecture-decisions/0013-deploy-experimental-readonly-public-sysml-api.md)
for the decision, the fail-closed rules, and the standards follow-ups.

The same host serves the bounded interactive model viewer at
`https://viewer.de4sdv.org`. See
[ADR 0016](../docs/architecture-decisions/0016-publish-bounded-public-ask-viewer.md)
for the separate application/model identity contract and abuse controls.

## What is served

- The pinned pilot Systems Modeling API implementation
  (Systems-Modeling/SysML-v2-API-Services `0af711b1`), the same revision the
  privileged DE4SDV full-model workflow validates.
- One exact validated Git revision of the DE4SDV baseline, imported into this
  deployment's own API repository through the existing validated import path.
  The import preserves element UUIDs from the official Syside export. The
  deployment repository generates its own Project/Commit UUIDs instead of
  reusing the privileged CI run's ephemeral UUIDs.
- Swagger/OpenAPI documentation from the implementation at `/docs`.
- A machine-readable status document at `/deployment-status.json` checked with a
  strict shape by `deployment/scripts/verify_public_api.py`. It publishes:
  - the served Git SHA and deployment-specific SysML project/commit UUIDs;
  - the semantic-authority identity (`baseline.semantic_authority`, `sai-…`);
  - the served model (`baseline.served_model`: export digest, element count, and
    content digest);
  - the recorded export-document identity (`baseline.export_documents`, with those
    same fields); and
  - the deployment timestamp and read-only/experimental status.

## What is blocked (by design)

- Everything except GET/HEAD/OPTIONS → rejected 405 at the reverse proxy,
  including unknown/extension methods (positive allowlist).
- Any direct network path to the API or PostgreSQL (no published ports).
- Remote MCP endpoints (MCP stays stdio; clone the repo and point it here).

## Layout

```text
deployment/
  compose.yaml                  proxy, Ask viewer, model API, and database stack
  ask_viewer/Dockerfile         pinned non-root Python runtime; no application files
  ask_viewer/entrypoint.py      revision gate, run from the mounted checkout
  sysml2-api/Dockerfile         pinned upstream + restart-safety config patch
  sysml2-api/conf/…             production config layer
  sysml2-api/docker-entrypoint.sh
  caddy/Dockerfile              Caddy 2.8.4 + pinned caddy-ratelimit (xcaddy)
  caddy/Caddyfile               TLS, strict method allowlist, limits, status doc
  scripts/provision-server.sh   one-time host provisioning (Docker, ufw, secrets)
  scripts/deploy.py             fail-closed validated deployment (host-side)
  scripts/verify_public_api.py  external public verification
  scripts/verify_public_ask.py  Ask identity, policy, live-query and Feature Configurator verification
  scripts/monitor_public_ask.py GET-only health and revision monitor
  status/                       runtime status dir on the host (${DEPLOY_DIR}/status)
```

## Image pins (exact)

- `postgres:16-alpine` by digest
  `sha256:cf78e76683b9ca8c5733cbbdce6c9262b45b6767934dd0a95e671f9a0fc20685`
- Caddy: built by `caddy/Dockerfile` from digest-pinned
  `caddy:2.8.4-builder-alpine` and `caddy:2.8.4-alpine` stages. The build runs
  `xcaddy build v2.8.4 --with github.com/mholt/caddy-ratelimit@b8d8c9a9d99ee352d675cbbe416ec2b489fc8cab`.
  That is the newest module revision compatible with the builder's Go 1.23;
  re-pin when upstream returns to a compatible `go` directive. The built binary
  asserts the `rate_limit` module is present.
- `sysml2-api`: built from `sysml2-api/Dockerfile` (JDK 11 builder / JRE 11
  runtime, both digest-pinned; sbt-launch 1.2.8 SHA-256-verified in-build).

## First deployment — required sequence

The first public deployment must use a **Git SHA on `main` that contains these
deployment files**. Do not deploy any pre-#176 SHA (for example `85a54b9…`):
that revision predates the deployment implementation.

1. Merge PR #176 → obtain the resulting `main` SHA.
2. Run `Privileged Full-Model API Ingestion` for that exact `main` SHA; it
   must complete green and upload `full-model-api-ingestion-<sha>`.
3. Provision the host (one-time):
   - Create the Cloudflare DNS record (DNS-only, not proxied, so Let's
     Encrypt HTTP-01 works):
     `sysml-api.de4sdv.org. IN A <SERVER-IPv4>`
   - As root on the server:
     `ACME_EMAIL=<email> bash deployment/scripts/provision-server.sh`
   - Set GitHub secrets `DEPLOY_SSH_KEY`, `DEPLOY_SSH_HOST`, `DEPLOY_SSH_USER`,
     and `DEPLOY_SSH_KNOWN_HOSTS` (environment `sysml-api-production`).
4. Run `Deploy Public SysML API` (manual `workflow_dispatch`) with that exact
   `main` SHA. The workflow performs these steps:
   - Verify the privileged run metadata (workflow file, `success`, `head_sha`
     equality, and unambiguous selection).
   - Create and verify a Git bundle from the runner's canonical exact-SHA
     checkout.
   - Transfer the Git bundle over the pinned SSH channel and clone an exact
     Git checkout on the host.
   - Transfer the validated ingestion bundle and run `deploy.py`.
   - Import the validated export into the deployment's own API repository.
   - Require 0 unresolved and 0 ambiguous ontology mappings, write the
     deployment-specific binding, and only then expose the proxy.
5. Wait for mandatory external public verification to finish; it cannot be
   skipped. It proves:
   - HTTPS and the strict method allowlist (including a nonstandard method);
   - the status document and deployment-specific project/commit; and
   - the known element by API UUID and >50k-element pagination.
6. Publish/record the resulting deployment-specific API tuple from
   `https://sysml-api.de4sdv.org/deployment-status.json`.

## Availability guarantee (honest wording)

This is a single-host compose stack without a blue/green switch. Every
deployment (including a redeploy) follows this fail-closed sequence:

```text
stop public Caddy
  -> start/restart postgres + sysml2-api
  -> import exact validated export
  -> deployment-specific semantic validation
  -> write deployment-status.json
  -> start Caddy
```

Caddy is stopped FIRST and is only started again after the new
deployment-status.json has been published. If the import or validation
fails, Caddy stays stopped: a partially validated baseline is never publicly
reachable, and a stale status document is never served. The cost is downtime
for the import window; treat deployments as short planned maintenance
windows. This downtime is an explicitly accepted property of the
single-host design, not an accidental gap.

## SSH host-key verification (out of band)

The workflow does NOT trust `ssh-keyscan`. The host key must be established
out of band by the repository owner:

1. After first boot, read the host's public keys from the Hetzner console or a
   first trusted SSH attempt:

   ```bash
   for f in /etc/ssh/ssh_host_*_key.pub; do ssh-keyscan -t ed25519,rsa <host> 2>/dev/null | head; done
   ```

   Alternatively, run `ssh-keyscan -H <host>` once from a trusted machine.
   Visually verify the fingerprint against the Hetzner console or recovery view,
   then store the lines.
2. Put those lines into the `DEPLOY_SSH_KNOWN_HOSTS` secret.
3. The workflow writes them verbatim to `known_hosts` and connects with
   `StrictHostKeyChecking=yes`: any mismatch aborts the deployment.
4. Re-verify the key after any server rebuild/recreation and update the
   secret.

## Restart persistence and stale data

- `restart: unless-stopped` on all services plus the `create-drop` → `update`
  schema patch means the service survives reboots without losing the imported
  model. Schema creation happens once; committed model data is never dropped.
- Each deployment recreates `/srv/de4sdv/artifacts/incoming` after removing
  previous artifacts, then stages its bundle there.
- The host clones a fresh checkout from the checksum-verified Git bundle and runs
  `git reset --hard` plus `git clean -ffd` at the exact SHA. No stale files or
  artifacts from previous deployments can leak in.
- The host never fetches source from GitHub, so production correctness does not
  depend on anonymous Git smart-HTTP behavior. It still retains a real Git
  checkout with the canonical repository URL as `origin`.

## Secrets hygiene

- DB password and Play secret: generated on the host, stored in
  `${DEPLOY_DIR}/sysml2-api.env` (0600), never in git, never in images.
- GitHub side: deployments require `DEPLOY_SSH_KEY`, `DEPLOY_SSH_HOST`,
  `DEPLOY_SSH_USER`, and `DEPLOY_SSH_KNOWN_HOSTS`. Workflows write the SSH key
  with mode `0600`, never print it, and delete it after every run. The host key
  comes from the out-of-band `DEPLOY_SSH_KNOWN_HOSTS` secret (see above), never
  from dynamic discovery. The Syside license never touches the deployment host
  because the privileged GitHub workflow produces the exports.
- The status document contains no secrets and no internal paths.

## Ask-model deployment

The Ask-model service is a separate manual deployment. It does not ingest or
copy the model. It mounts the current deployment binding read-only and queries
the model API over the internal container network.

Before the first run:

1. Confirm the native Pages mirror works at
   `https://de4sdv.github.io/DE4SDV/`, then remove `viewer.de4sdv.org` as the
   GitHub Pages custom domain.
2. Move the DNS-only `A` record for `viewer.de4sdv.org` to the existing
   deployment host. This is a controlled cutover: DNS cannot route only
   `/ask`. Keep the previous Pages DNS target recorded for manual reversal.
3. Add `NOUS_API_KEY` to the protected `sysml-api-production` GitHub
   environment.
   - The workflow transfers it over the pinned SSH channel into
     `/srv/de4sdv/ask-viewer.env` with mode `0600`.
   - The key is never committed or sent to the browser.
4. Merge the reviewed deployment change and run **Deploy Public Viewer with
   Ask-model** with that exact `main` SHA. The production environment approval is
   mandatory.

First, the workflow checks that DNS resolves to the deployment host and
transfers an exact Git bundle. It then starts the internal Ask container, waits
for semantic warmup, validates the proxy configuration, and recreates the
proxy. External verification makes exactly one paid query after checking
identity and policy. On host-side failure, the workflow restores the previous
checkout and proxy. Because DNS is outside that transaction, restoring the
former public Pages route also requires manually restoring its custom-domain
setting and DNS target. The native Pages URL remains available throughout.

Public controls are deliberately tighter than the read-only model API. They
enforce three Ask requests per remote host per minute, sixty globally per hour,
and one hundred twenty globally per day. They also enforce one active inference
call, a 16 KiB body limit, and exact same-origin checks. The scheduled monitor
is GET-only and does not consume inference quota. These are abuse controls and
a daily request ceiling, not an exact monetary guarantee. Monitor inference
usage and stop the Ask service if traffic or cost becomes abnormal.

### DE4SDV Guide (`/api/repo-chat`)

The same viewer container also serves **DE4SDV Guide**, the repository
assistant: a separate capability from Ask the model, on its own endpoint
`POST /api/repo-chat` (`tools/sysml_html_viewer/repo_guide.py`). It answers
newcomer questions about repository documentation, ADRs, tooling, and
contribution workflow without a vector database. Answers are grounded in the
**exact deployed checkout** via a deterministic SQLite FTS5 retrieval index
built lazily by the server. The index excludes `.git`, secrets/environment
files, build output, caches, and generated assets. Retrieval is keyed to the
checkout's HEAD, so the index rebuilds when deployment moves to a new SHA.
Source references in answers are GitHub links pinned to the deployed application
SHA.

Authority boundary (also stated in the UI and viewer README): DE4SDV Guide is a
**generated** repository and documentation assistant, not an engineering or
model authority. It never queries the Systems Modeling API and never falls back
to Ask the model, nor the reverse. When no trustworthy repository context matches
a question, the endpoint returns 404 and the guide says it cannot answer rather
than guessing. The proxy route mirrors `/ask` hardening with POST-only requests
and the same 16 KiB body limit. It uses an independent rate-limit budget
(`guide_global`, `guide_daily`, `guide_per_ip`) so the two capabilities never
consume each other's hourly or daily spend. No server-side user memory or
accounts exist in V1; conversation state is browser-local.

## Runtime contract

Owner decision 2026-10-11 retired the model-authority bundle, closure, and
activation ceremony. The Ask viewer and the semantic MCP server now start from
four things and nothing else:

1. **A clean checkout of the deployed commit.**
   - On the host, `/srv/de4sdv/DE4SDV` is mounted read-only into `ask-viewer`.
   - The `ask-viewer` image holds only the Python runtime, so its entry point
     and the viewer run from this checkout.
   - `deploy.py` builds the image before stopping the proxy, so a Dockerfile
     change takes effect and a failed build changes nothing.
2. **The deployment binding.**
   - This deployment's own import writes
     `/srv/de4sdv/artifacts/current/de4sdv-full-model-binding.json`. It is a
     revision binding v2 with ingestion-validated kernel bindings (ADR 0011) and
     the `served_model` record.
   - The `served_model` record names the validated export (file digest), its
     element count, and its content digest.
   - The importer writes it only after full-payload read-back finds every
     API-listing element equal to the export. Schema padding without a value is
     ignored, and numbers compare by value.
   - The binding also records the export's `export_documents`: each element's
     source document and references to elements outside the export, which the
     API listing omits.
   - The method checks read them over the API, so the binding is about 11 MB.
   - `deploy.py` requires the record to match the privileged import's digest,
     export, and element count. It publishes that identity as
     `baseline.export_documents` in `deployment-status.json`.
3. **The deployed API.** `http://sysml2-api:9000` inside the compose network.
4. **One startup check** (`de4sdv/semantic/deployment_runtime.py`). It
   refuses unless all of these hold:
   - **right commit:** the checkout HEAD is the deployed commit, and the binding
     is a passed full-model binding of the expected model revision. The
     application revision must descend from that model revision;
   - **clean tree:** `git status --porcelain` is empty;
   - **same semantic authority:** the `sai-` identity recomputed from the
     checkout equals the binding's. It is computed from the contract data in
     `de4sdv/semantic/contract-data/`, file paths included;
   - **served model = validated export:** the binding records the served
     model, and no corpus is used unless its content digest is exactly that
     record's. This part runs when the corpus loads (the warm-up). Snapshots
     other than the export are ignored. If an API corpus is not the export, it
     is refused along with every semantic answer. The corpus must also hold
     exactly the elements that the binding's export documents list.

Environment. The ask-viewer needs `DE4SDV_APP_GIT_SHA` (the deployed commit;
`deploy.py` and the Ask deploy workflow set it); the binding path and API URL
are fixed in `compose.yaml`. The MCP server takes `--api-url`, `--binding` and
`--expected-git-revision` (or `DE4SDV_SYSML_API_URL`, `DE4SDV_REVISION_BINDING`
and `DE4SDV_EXPECTED_GIT_SHA`) and runs from a clean checkout of that commit.
There is no authority selector and no bundle variable: compose no longer
reads `DE4SDV_SEMANTIC_AUTHORITY` or `DE4SDV_MODEL_AUTHORITY_BUNDLE[_ID]`.

Refusal is loud. A refused startup makes `/ask-status.json` report
`semantic_authority.kind == "invalid"` with the reason, and the viewer then
answers only on the labeled regex path. The MCP server exits with status 2
and does not start. `/ask-status.json` reports `startup_check`, the served
`semantic_authority` (`sai-…`), `served_model`, `export_documents` and
`served_model_check`. The post-deploy verifier (`verify_public_api.py`), the
Ask verifier (`verify_public_ask.py`) and the scheduled monitor
(`monitor_public_ask.py`) compare them with `deployment-status.json`. The
post-deploy verifier requires `export_documents`; the other two compare it
when the status document records it. Nothing is declared by hand.

## Release

Three commands. The only owner gate is the `sysml-api-production` approval.

```bash
# 1. Privileged run at the exact main tip (licensed export, CI import
#    rehearsal with the three batteries, release evidence over the export).
gh workflow run privileged-full-model-api-ingestion.yml --repo de4sdv/DE4SDV \
  --ref main -f ref=<SHA>

# 2. Deploy that SHA; approve sysml-api-production when GitHub asks. The
#    verifier waits for the Ask warm-up and its served-model check.
gh workflow run deploy-public-sysml-api.yml --repo de4sdv/DE4SDV \
  --ref main -f git_sha=<SHA>

# 3. Re-point the agents' MCP server: the byte-exact deployment binding and
#    a clean checkout of <SHA>; then restart the agent sessions.
scp deploy@<host>:/srv/de4sdv/artifacts/current/de4sdv-full-model-binding.json \
  ~/.hermes/de4sdv-semantic/binding.json && \
  git -C ~/.hermes/de4sdv-semantic-worktree checkout --detach <SHA>
```

Agents set `DE4SDV_EXPECTED_GIT_SHA=<SHA>` and drop any
`DE4SDV_SEMANTIC_AUTHORITY` or `DE4SDV_MODEL_AUTHORITY_*` entries from their
MCP configuration. Step 1 must finish green: the deploy refuses a SHA without a
successful privileged run. `scripts/check_release_evidence.py` is that run's
release gate. It checks revision, export digest, served model, binding, kernel
bindings, coverage, and battery identities. It also checks runtime answers over
the export (K pair, EvidenceContract closure, and VerificationCase grounding).

After the deploy succeeds, sync the
[production-release table](../configuration-management/baseline-register.md#production-releases)
of the baseline register from GitHub Actions metadata and commit the update in
a pull request:

```bash
python scripts/sync_baseline_register.py --write
```

Run `python scripts/sync_baseline_register.py --check` before cutting a
versioned release to confirm no production deployment is missing from the
register.

The CI import rehearsal in step 1 was planned to stop two releases after the
ceremony retirement. It still runs, because the successor parity's API half
needs the import. By default, step 1 runs the full baseline import, three API
batteries, two isolated Syside export checks, and release evidence. Two extra
candidate API imports, MC-14 correspondence, and pilot read-back are opt-in
(`-f include_candidate_imports=true`) for `Method Core Operational Evidence`
candidate-binding artifacts. Five releases ran under the earlier
all-three-imports contract from 2026-10-15 to 2026-10-28. For those runs, step 1
took 2 h 32 min to 3 h 43 min, and step 2 took 50 to 74 minutes after approval.
Before the contract, step 1 took 4 h 9 min in
[run 38095581274](https://github.com/de4sdv/DE4SDV/actions/runs/38095581274).
Its retained slow steps took 11,705 seconds (about 195 minutes).

While rollback to `063c4fb1` remains supported, leave the legacy `063c4fb1`
lines in `/srv/de4sdv/sysml2-api.env` (`DE4SDV_SEMANTIC_AUTHORITY`,
`DE4SDV_MODEL_AUTHORITY_BUNDLE`, `DE4SDV_MODEL_AUTHORITY_BUNDLE_ID`) and the
bundle under `/srv/de4sdv/artifacts/model/` in place. Current compose ignores
them, and the rollback below needs them.

## Rollback

Rollback is a redeploy of the previous release. The release before the
ceremony retirement is `063c4fb1f2763a366874118f3b78d9841e0d11b4` (bundle
`mab-32da05b896fee9d5a47874e7f305f741`, privileged run `38095581274`). It needs
its own workflow definition and verifier, so dispatch it from the
`release-2026-10-11` tag. Main's deploy workflows refuse that revision before
any host change.

Before step 1, set `ARTIFACT_RUN_ID=38095581274` only while its
`full-model-api-ingestion-063c4fb1f2763a366874118f3b78d9841e0d11b4` artifact
is unexpired. Use the same verified run ID for redeploy and R5. After expiry,
obtain a fresh run as described below; the local archive alone does not
satisfy either command's provider checks.

```bash
# 0. Once, before it is needed (a repository write: Orkun).
git tag -a release-2026-10-11 063c4fb1f2763a366874118f3b78d9841e0d11b4 -m "method release: production at 063c4fb1" && git push origin release-2026-10-11

# 1. Redeploy 063c4fb1 with its own workflow; approve sysml-api-production.
: "${ARTIFACT_RUN_ID:?set to a successful run with an unexpired exact-SHA artifact}"
gh workflow run deploy-public-sysml-api.yml --repo de4sdv/DE4SDV --ref release-2026-10-11 \
  -f git_sha=063c4fb1f2763a366874118f3b78d9841e0d11b4 -f artifact_run_id="$ARTIFACT_RUN_ID" \
  -f expected_semantic_authority=mab-32da05b896fee9d5a47874e7f305f741

# 2. Re-close its bundle at the new deployment binding (the redeploy minted new
#    project/commit UUIDs, so the earlier deployment-bound closure no longer fits).
~/release/r5-closure.sh 063c4fb1f2763a366874118f3b78d9841e0d11b4 "$ARTIFACT_RUN_ID" \
  mab-32da05b896fee9d5a47874e7f305f741 --apply

# 3. Install the re-closed bundle and recreate only the ask-viewer.
~/release/r6-activate.sh 063c4fb1f2763a366874118f3b78d9841e0d11b4 \
  mab-32da05b896fee9d5a47874e7f305f741 \
  ~/release/work/063c4fb1f276/r5/out/closed/de4sdv-model-authority-bundle.json --apply
```

This is the R4→R5→R6 sequence that activated 063c4fb1 on 2026-10-11 (each
release-kit script runs as a dry run without `--apply` first; agents re-point
with `~/release/r7-agent-rebind.md`). It takes about 2.5 hours. Between steps 1 and 3 the Ask viewer answers only on
the labeled regex path. Run 38095581274's full-model ingestion artifact expired on
2026-10-25T02:52:40Z. After that, before step 1, Orkun dispatches a fresh
privileged run using the old workflow at the rollback tag:

```bash
gh workflow run privileged-full-model-api-ingestion.yml --repo de4sdv/DE4SDV \
  --ref release-2026-10-11 -f ref=063c4fb1f2763a366874118f3b78d9841e0d11b4
# After completion and evidence review:
ARTIFACT_RUN_ID=<new-successful-run-id>
```

Verify the run checked out the exact old SHA, `ingest-and-validate` succeeded,
and the exact-SHA ingestion artifact exists once and is unexpired. Then run
steps 1–3 with that run ID. R5 validates and downloads that provider artifact;
it has no archive-consumption option. Keep `~/release/archive/063c4fb1/` for
recovery and diagnosis, not as an undocumented replacement for its download.
The fresh run's duration is not guaranteed by the historical estimate.

Once two releases exist under this contract, the previous release is itself a
contract release. Its rollback is step 1 alone (`--ref main`, no bundle).

The separate Ask deployment refuses pre-retirement revisions before SSH
setup. Its failure rollback runs only after activation was attempted and
requires the exact run-attempt backup and promotion marker to match the
requested SHA. Refusal, an unrelated backup or a foreign live revision cannot
authorize it to replace the source or recreate Ask/Caddy. Success cleanup
likewise removes only that attempt's owned recovery material.
Before failure rollback mutates source or invokes Compose, the owned backup
must resolve to a Git commit and contain the required Compose file. A damaged
backup is retained for diagnosis without replacing the valid live checkout.

## Known limitations

- The pilot implementation serializes large result sets server-side; complete
  model pagination is expensive upstream (measured during PR #174). Rate
  limiting bounds abuse; the real fix is upstream QueryService work (ADR 0013
  follow-ups).
- One isolated API project per imported baseline; chronological commits within
  a persistent project is a documented follow-up.
- Single-host availability model as described above.
