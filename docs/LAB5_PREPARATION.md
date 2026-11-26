# Lab 5 preparation report

Scope: preparation only. Checked on 26 November 2026 (Asia/Qyzylorda); raw
machine timestamps use UTC. No new MongoDB or nginx configuration, record API,
load measurement, fault experiment or deployment screenshot was created.

## Baseline selection and branch state

Chosen baseline: `lab4`, commit `31bed4a4561e2cddc73fb06e6fb8af28a116fa19`.
The existing local `lab5` already pointed to this baseline with a clean worktree;
it was reused instead of deleting or recreating it. Preparation changes are local
and do not alter any previous laboratory branch or remote branch.

History inspection showed:

| Reference | Commit | Assessment |
|---|---|---|
| `origin/lab2` | `e94065b` | Revised standard-library HTTP server and durable SQLite job queue; a separate lineage. Its /time uses server_time and lacks served_by. |
| `origin/lab3` | `e2e77ef` | Containerized Flask /time and /echo with served_by; Kubernetes material. |
| `lab4`, `origin/lab4` | `31bed4a` | Extends Lab 3 with RustFS and Redis, v3 specification and stable R1–R18. Chosen to preserve the latest Flask functionality. |
| `main`, `origin/main` | `ddcd3f3` | Navigation README over an earlier Lab 3 snapshot. |
| `origin/lab5` | `e80eacb` | Previously completed Lab 5 from this chat; deliberately excluded from the current preparation baseline. |

The revised Lab 2 `/jobs` workflow was not merged into Lab 3/4. The queue example
files in this checkout do not imply that `/jobs` exists in the current Flask API.
Local branch and history snapshots are recorded in
[environment.json](../logs/preparation/environment.json); no remote fetch or push
was needed to inspect locally available references. Remote references are cached
local observations, not a claim of current GitHub state.

## Existing service and preserved behavior

`app/app.py`, `app/Dockerfile`, `app/requirements.txt` and `docker-compose.yml`
retain their Lab 4 contents. The source exposes six method/path combinations:

| Method and path | Behavior |
|---|---|
| GET /time | 200 with server-local time and OS hostname in served_by |
| POST /echo | 200 with original message; missing field/invalid JSON normally gives 400 |
| POST /files | Store UTF-8 text in configured S3-compatible RustFS; 201, file_id and size_bytes; 400 invalid content; 503 storage failure |
| GET /files/{file_id} | 200 content; 400 malformed UUID; 404 missing file; 503 storage failure |
| POST /counter/increment | Atomic Redis INCR on configured primary; 200 value/source or 503 |
| GET /counter | Primary/replica read via from parameter; 200 value/source; 400 invalid source; 503 storage failure |

The file-content limit is 1 MiB of UTF-8 bytes; the request-body limit is 2 MiB.
The Dockerfile uses Python 3.12 slim, installs requirements, and starts the existing
Flask development server on 0.0.0.0:5000. Runtime dependencies remain Flask,
boto3, redis and requests. No pymongo, nginx configuration or /records route was added.

The v3 specification remains the current baseline. Its obsolete phrase claiming
that Redis endpoints are not yet implemented was corrected to match the source;
contracts and requirement numbers were not changed. New v4 requirements are deferred.

## Reuse and scope decisions

| Component | Preparation decision / future role |
|---|---|
| Flask source and Dockerfile | Preserve and reuse; /time served_by already supports future balancing observations |
| Dependency file and environment configuration | Preserve; add only later stage dependencies when implementation is authorized |
| spec.md R1–R18 | Preserve traceability; extend later without renumbering existing requirements |
| RustFS /files and Redis counter endpoints | Preserve source functionality; their legacy dependencies should be optional in the future default Lab 5 stack |
| Current Compose file | Preserve the Lab 4 configuration during preparation; it has no API service and is not yet a Lab 5 stack |
| Kubernetes manifests | Preserve as Lab 3 history; Docker Compose is sufficient for the future local lab |
| Queue examples and exp/ scripts | Preserve as history; not required for future record persistence/balancing; do not run state-changing experiments now |
| Existing logs/screenshots | Preserve and clearly label as historical, not new proof |

## Prepared structure

- `app/`: existing API, Dockerfile, requirements; added a build-context exclusion file.
- `tests/`: bounded standard-library preparation checker and English instructions.
- `logs/preparation/`: actual environment, image build, HTTP responses and package snapshot.
- `screenshots/`: existing images retained; English README distinguishes old evidence.
- `docs/LAB5_PREPARATION.md`: this report; root README now explains the actual stage in English.

No existing API endpoint was deleted or rewritten. Cache patterns were added to
.gitignore so local verification does not create accidental source-control artifacts.

## Environment and image build

| Check | Observed result |
|---|---|
| Docker client and engine | 29.2.0, reachable Docker Desktop Linux engine |
| Docker Compose | v5.0.2; existing compose config validation exited 0 |
| Python on host and existing .venv | 3.13.12 |
| Host physical memory visible to Windows | 15.19 GiB |
| Host available memory in captured snapshot | 1.15 GiB |
| Docker memory budget | 7,899,131,904 bytes = 7.36 GiB; 12 virtual CPUs |
| Existing REST image build | Exit 0; tag distributed-systems:lab5-preparation |
| Built image ID | `sha256:5f9294c701c8362bd90c7e6c488257536390eae5c16332e11ee1ae0758141935` |
| Existing external port conflict | 8080 is used by another project's backend; select a free loopback port (for example 18080) at the deployment stage |

The host has more than 8 GB of installed/visible memory, but free headroom is low
and Docker's budget is below 8 GiB. This does not establish sufficient capacity
for three MongoDB processes plus three APIs and nginx. Free resources or adjust
Docker's allocation, then recheck before deployment; no cluster capacity claim is made.

Actual build output: [build.txt](../logs/preparation/build.txt).
Result metadata: [build_result.json](../logs/preparation/build_result.json).
Exact image package versions: [packages.txt](../logs/preparation/packages.txt).
The original dependency ranges and floating python:3.12-slim tag mean a later
uncached build can resolve different versions; the captured versions identify this build.

## Bounded baseline verification

Command: `python tests/check_preparation.py`. The original image CMD started a
real Flask process. Requests were sent over loopback inside a temporary container
with `--network none`, no host ports and a local S3 endpoint. Placeholder SDK
credentials and disabled metadata lookup prevented reliance on AWS. Existing
RustFS/Redis containers and their data were not used or changed.

| Request | Expected status | Actual status | Observation |
|---|---|---|---|
| GET /time | 200 | 200 | Matched; time is a string; served_by = lab5-preparation |
| POST /echo | 200 | 200 | Matched; Exact message preserved |
| POST /echo | 400 | 400 | Matched; JSON response captured |
| POST /files | 400 | 400 | Matched; JSON response captured |
| GET /files/not-a-uuid | 400 | 400 | Matched; JSON response captured |
| GET /counter?from=invalid | 400 | 400 | Matched; JSON response captured |
| GET /counter?from=primary | 503 | 503 | Matched; JSON response captured |
| GET /counter?from=replica | 503 | 503 | Matched; JSON response captured |
| POST /files | 503 | 503 | Matched; JSON response captured |

All nine expected baseline responses matched. This is not a full functional test
suite or evidence of successful file persistence, Redis increments/replication,
MongoDB operation, load capacity or fault recovery.

An additional wrong-shape input diagnostic, `POST /echo` with JSON `["message"]`,
returned HTTP 500. The existing code checks field membership without first
requiring a JSON object, then indexes the list using a string. This is an inherited
input-validation defect, not a passing negative test; it is documented and left
unchanged in this preparation-only stage. A later narrowly scoped fix should return
400 for non-object JSON and preserve valid echo behavior.

Raw results: [smoke.json](../logs/preparation/smoke.json).
Runtime output and traceback: [container.txt](../logs/preparation/container.txt).
The checker removed its own container after completion.

## Problems and deployment readiness

1. The former root README described Lab 3 and a missing PDF while Compose actually
   defines Lab 4 storage only. The new English README corrects that orientation.
2. S3 client creation is eager at import. Without explicit local SDK configuration,
   boto3 can attempt credentials discovery/metadata access or select AWS endpoints.
   Preparation verified explicit local configuration with all external networking
   disabled. A later isolated Lab 5 startup must retain local-only behavior and
   consider lazy/optional legacy storage initialization without removing routes.
3. Redis defaults 6379/6380 in source differ from Lab 4 host mappings 16379/16380;
   specify environment ports for a host run. Container DNS names and ports must be
   configured explicitly when designing the future Compose stack.
4. The inherited /echo non-object-payload defect is reproduced above.
5. Memory availability is insufficiently established for the full future stack.
6. Local lab5 and cached origin/lab5 now represent different stages. No pull,
   merge, reset of the remote, or force-push was performed. Publishing this renewed
   preparation history will require an explicit branch/history decision later.
7. The Flask development server and broad dependency ranges are acceptable for
   baseline preparation; production-style serving and reproducibility decisions
   are deferred until the later environment/testing design.

Readiness: the source baseline, directory structure, Docker image build and isolated
API startup are verified. The project is ready for the next design/implementation
stage after resource headroom is checked and the inherited startup/validation
issues are addressed or explicitly scoped. MongoDB 7 replica-set deployment itself
is not implemented or verified. Work stops at preparation.
