# Laboratory Work 5 NoSQL Fault Tolerance and Load Balancing

Specification version: 4

## Purpose and scope

This local Flask service stores text records in MongoDB and runs as three stateless
API replicas behind nginx. Parts A and B configure storage, replication and load
balancing. Part B3 distribution measurements and Part C functional, load and failure
experiments are pending; this specification defines their future acceptance criteria.
No observed performance or recovery result is claimed by this document.

## Architecture and configuration

Exactly seven application-stack containers run continuously:

| Service | Configuration | Role |
|---|---|---|
| mongo1, mongo2, mongo3 | mongo:7, replica set rs0, internal port 27017 | One primary and two secondaries in a healthy initialized set |
| api1, api2, api3 | Same app/ build context, respective hostnames, internal port 5000 | Stateless Flask HTTP API |
| nginx | nginx:1.27, internal port 80 | Round Robin reverse proxy; host binding 127.0.0.1:8080:80 |

Compose project name: `lab5-parts-ab`. Its network and named volumes are separate
from other Docker projects. Each MongoDB node has its own volume mounted at
`/data/db`. No MongoDB or API port is published to the host.

All MongoDB nodes start with `--replSet rs0 --bind_ip_all`. `init-replica.js`, mounted
read-only into mongo1 at `/scripts/init-replica.js`, explicitly initializes:

- member 0: mongo1:27017
- member 1: mongo2:27017
- member 2: mongo3:27017

Initialization is manual and safe to repeat. It preserves an existing rs0 and data;
it does not reconfigure members or designate a permanent primary. After first
initialization, allow election and synchronization to finish before evaluating
member states. MongoDB ping health checks indicate process readiness, not proof of
an elected primary or successful record operations. No initializer service is used.

Each API receives the same required `MONGO_URI` environment variable:

```text
mongodb://mongo1:27017,mongo2:27017,mongo3:27017/?replicaSet=rs0
```

A module-level MongoClient is reused across requests. It selects the primary for
reads by default. Settings: serverSelectionTimeoutMS=3000, connectTimeoutMS=1000,
socketTimeoutMS=4000 and total client-side operation timeoutMS=5000. Driver read
and write retries are disabled, and there are no application-level retry loops.
The collection uses WriteConcern(w="majority"). The primary and at least one other
voting data-bearing member must acknowledge the write before POST returns 201.
A 503 does not prove the write was never committed; its outcome may be ambiguous.

nginx uses default Round Robin with max_fails=1 and fail_timeout=5s. Eligible
connection errors, timeouts and HTTP 502 may be retried on another upstream, up to
three upstream attempts. `non_idempotent` is not enabled: an already-sent POST is
not blindly replayed. Application-generated 400, 404 and 503 are passed through.
Connect timeout is 1s, send/read timeouts are 10s; the latter exceed the API's 5s
database-operation budget. Proxy timeouts are not a whole-request SLA.

## REST API contracts

All bodies below are JSON. served_by is socket.gethostname() of the handling API.

| Method and path | Input | Success | Errors |
|---|---|---|---|
| GET /time | No body | 200: time string YYYY-MM-DD HH:MM:SS and served_by string | No database dependency |
| POST /echo | JSON object containing message, whose value may be any JSON value | 200: message with the original value | 400: {"error":"field 'message' is required"} for invalid JSON, a non-object body or missing message |
| POST /records | JSON object containing text of type string | 201: id UUID string, original text string, served_by string | 400: {"error":"field 'text' must be a string"}; 503: storage error below |
| GET /records/{id} | Record identifier as a path string | 200: id, original text and served_by, same types as creation | 404: {"error":"record not found"}; 503: storage error below |

Storage error body: `{"error":"storage unavailable"}`. PyMongoError on insertion
or lookup is mapped to HTTP 503. A missing record is returned as 404 only after a
successful database lookup, not when the database is unavailable.

/time uses server-local time. /echo preserves message presence semantics, including
null and empty values, without introducing message-type validation. /records
accepts empty strings and Unicode and preserves text exactly. Identifier lookup
uses the supplied string as _id; unknown strings, including malformed UUID strings,
return 404 rather than a separate validation status. MongoDB's _id field name and
internal document representation are not exposed in API responses.

## Data model and persistence

Database: lab5. Collection: records.

```json
{"_id":"generated-uuid-string","text":"original text"}
```

Every POST generates a fresh UUID using uuid.uuid4(). MongoDB stores the document;
API memory, local files and per-replica filesystems do not store business records.
MongoDB connection pools are process resources, not persistent application state.
A record created through any replica must be readable through every other replica.

MongoDB named volumes survive ordinary container recreation and `docker compose
down`. Acknowledged records must remain readable after a single-node failure and
recovery, under the assumptions below. Volumes must be retained; data loss caused
by deliberate volume deletion or host disk failure is outside this local exercise.

## Numbered functional and infrastructure requirements

Identifiers R1–R3 are retained for the basic API. New requirements use R19 onward;
the numbering gaps are intentional and are not additional active requirements.

| ID | Individually verifiable requirement | Future verification |
|---|---|---|
| R1 | GET /time returns 200 with a formatted time and actual serving hostname. | Inspect HTTP status, fields and container hostname |
| R2 | POST /echo returns 200 with the original message value for a valid JSON object containing message. | Positive requests including null/empty message |
| R3 | POST /echo returns 400 for invalid JSON, non-object JSON or missing message. | Negative requests |
| R19 | POST /records returns 201 with a new UUID, original text and actual serving hostname. | Create and inspect fields |
| R20 | GET /records/{id} returns 200 and the exact previously stored id/text. | Create/read round trip |
| R21 | Invalid JSON at POST /records returns 400. | Malformed JSON request |
| R22 | Missing text at POST /records returns 400. | Empty object |
| R23 | Non-string text or a non-object JSON body at POST /records returns 400. | Null, number, list and string body cases |
| R24 | Empty and Unicode text are accepted and preserved exactly. | Empty and multibyte round trips |
| R25 | An unknown record identifier returns 404 after successful lookup. | Fresh unused UUID and unknown path string |
| R26 | PyMongoError in record creation or retrieval produces 503 with the specified storage-error JSON. | Later failure checks for both operations |
| R27 | Creation returns 201 only after a majority-acknowledged insertion. | Configuration inspection and later integrity checks |
| R28 | A healthy initialized rs0 has three named members, exactly one PRIMARY and two SECONDARY nodes. | rs.status after initialization/convergence |
| R29 | Repeating init-replica.js preserves existing configuration and stored records. | Repeat initialization and compare configuration/data |
| R30 | Acknowledged records survive API restart and ordinary MongoDB container recreation using retained volumes. | Read the same ids before and after recreation |
| R31 | Three stateless, identically built API replicas share MongoDB; a record created through one is readable through the others. | Hostname observations and cross-replica reads |
| R32 | At least two distinct API hostnames answer 30 GET /time requests through nginx. | Pending Part B3 manual distribution check |
| R33 | With one API replica stopped, remaining replicas continue serving record reads/writes; the stopped replica is absent from the distribution. | Later read/write probes and distribution while stopped |
| R34 | With the primary unavailable and two mutually reachable members remaining, MongoDB automatically elects an eligible primary. | Later primary-failure experiment and member-state checks |
| R35 | Successful record operations recover within the proposed 30s target from failure-command start, and previously acknowledged records remain readable. | Later timestamped probes and integrity checks |
| R36 | Unavailable storage produces a JSON 503 response within the proposed 7s local HTTP target. | Later request-duration measurements for GET and POST |
| R37 | The later load evaluation runs 10, 50 and 100 concurrent users for 60s each, retaining request counts, failures, RPS, p50 and p95. | Part C load measurements |
| R38 | At every healthy load level, aggregate p95 is at most the proposed 500ms target. | Compare later latency measurements |
| R39 | At every healthy load level, the failed-request percentage is at most the proposed 1% target. | Compare failures / total requests |
| R40 | At every healthy load level, throughput is at least the proposed 2 requests/s per user: 20, 100 and 200 RPS respectively. | Compare later throughput measurements |
| R41 | Exactly seven stack services are configured; only nginx publishes host port 8080 on loopback. | Compose configuration and later container inventory |

## Numerical acceptance targets for later experiments

The values in R35, R36 and R38–R40 are proposed laboratory acceptance targets,
not observed measurements, assignment guarantees or universal MongoDB guarantees.
The 7s storage-error response target allows local HTTP overhead beyond the 5s
driver-operation budget; it is evaluated without unrelated request saturation.

Future healthy load uses a 3:1 GET /time to POST /records mix, small text payloads,
and approximately 0.1–0.5s user think time. Run each level separately, with no
failure experiment in parallel. Report measured p50/p95, errors and wall-clock
throughput, even if a target fails. A growing throughput curve does not establish
saturation; explain when the offered load never reaches a capacity limit.

Failure acceptance must distinguish reads from writes, retain timestamps and
check acknowledged records during and after recovery. R33 concerns continuing
service through the remaining replicas; an in-flight non-idempotent request may
still fail or have an ambiguous outcome and must not be silently replayed.
No fixed number of 503 responses is required. Report observed errors honestly.

## Assumptions and limitations

- Local Docker Engine and Compose are available, a free loopback port 8080 is
  available, and sufficient RAM is reserved for three database nodes and three APIs.
  At least 8GB host RAM is recommended; shared-host free memory must also be checked.
- MongoDB initialization is explicit. Full Compose startup does not initialize an
  empty replica set; record operations may return 503 until manual initialization
  and election complete. /time and /echo do not need the database.
- At most one MongoDB member fails at a time; the other two retain data and can
  communicate. A minority partition cannot acknowledge majority writes.
- During primary election, writes and this primary-directed read path may return
  temporary 503. Duration depends on detection, election, driver state and host load;
  it is not guaranteed to be exactly 10–15 seconds.
- The majority-write configuration favors consistent acknowledged writes over
  continuous write availability during partition. A node-stop exercise is not a
  complete simulation of every CAP partition. Primary reads use the driver's default
  read concern and do not claim linearizability or a snapshot across HTTP requests.
- Training MongoDB has no authentication or TLS and is reachable only inside the
  Docker network. It is not a configuration for public production exposure.
- UUID collisions are assumed negligible. Requests are small enough for nginx's
  default 1MiB HTTP-body limit and MongoDB's document limit. No custom text-size
  restriction is introduced in the application; large-body behavior is outside the
  planned small-payload load workload.
- Flask's existing development server is retained for this university exercise.
  Dependency ranges and image tags may resolve to different compatible versions.
- nginx resolves API service names at startup. After recreating API containers with
  new addresses, restart nginx to refresh resolution; ordinary stop/start is distinct.
- Three containers on one host do not tolerate loss of the entire host or disk.

## Verification boundary

Parts A/B are implemented for review. Permitted implementation checks are syntax,
dependency, Compose, image-build and nginx configuration validation. No Part B3
distribution run, functional acceptance result, load result, outage experiment,
screenshot, test report, PDF or ZIP is produced at this stage. The student will
collect runtime evidence separately after implementation.
