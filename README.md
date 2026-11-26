# Laboratory Work 5 NoSQL Fault Tolerance and Load Balancing

A local Flask REST service stores text records in a three-node MongoDB 7 replica
set. nginx 1.27 distributes requests across three identical, stateless API replicas.
Parts A and B are implemented, Part C1 tests are provided, and the Part C2 Locust
workload and Part C3 write probe are prepared for manual execution.
Experimental evidence is collected separately by the student. Contracts and
proposed acceptance targets are in [spec.md](spec.md), version 4.

## Technologies and architecture

Python 3.12, Flask, PyMongo, MongoDB 7, nginx 1.27 and Docker Compose.

```text
Client -> 127.0.0.1:8080 -> nginx -> api1 / api2 / api3 -> MongoDB rs0
                                                        PRIMARY
                                                        SECONDARY
                                                        SECONDARY
```

All API containers share one MongoDB URI, database lab5 and collection records.
Each document has a UUID _id and text. Writes require majority acknowledgement;
reads use the current primary by default. Any MongoDB member may become primary.
Only nginx publishes a host port. Exactly seven stack containers are configured;
manual replica-set initialization does not require an extra service.

## Project structure

```text
.
|-- .gitignore
|-- README.md
|-- docker-compose.yml
|-- init-replica.js
|-- nginx.conf
|-- spec.md
|-- requirements-test.txt
|-- app/
|   |-- .dockerignore
|   |-- Dockerfile
|   |-- app.py
|   `-- requirements.txt
|-- tests/
|   |-- test_api.py
|   |-- test_storage_errors.py
|   |-- locustfile.py
|   |-- probe.py
|   `-- TEST_CASES.md
|-- logs/
|   `-- .gitkeep
`-- screenshots/
    `-- .gitkeep
```

The tests directory contains the Part C1 suite, its expected-outcome catalogue and
the Part C2 load workload and Part C3 write probe. logs/ and screenshots/ hold
student-collected evidence. Existing evidence is preserved; preparing scripts
generates no experimental results.
No external cloud account is needed.

## Prerequisites

- Running Docker Engine and Docker Compose.
- Sufficient RAM for three MongoDB processes and three Flask replicas; at least 8GB
  host RAM is recommended, with adequate free memory and Docker allocation.
- A free host port 8080. Check `docker ps` and `Get-NetTCPConnection -LocalPort 8080
  -State Listen -ErrorAction SilentlyContinue` before startup. Resolve any conflict
  yourself; do not stop another Docker project automatically.
- Windows PowerShell. Host Python is optional; Python runs inside the API images.

Use the repository root for all commands. The Compose project is named
`lab5-parts-ab` to keep its network and volumes separate from other projects.
Do not override that name when following these instructions.

## Start MongoDB and initialize the replica set

```powershell
docker compose up -d mongo1 mongo2 mongo3
docker compose ps
```

Wait until the three MongoDB services report healthy, then initialize explicitly:

```powershell
docker compose exec mongo1 mongosh --quiet /scripts/init-replica.js
```

The script initiates rs0 only if it is not initialized. Running it again preserves
existing configuration and records; it never resets or reconfigures the set.
Allow election and synchronization to complete, then inspect the state:

```powershell
docker compose exec mongo1 mongosh --quiet --eval "rs.status().members.map(m => m.name + ' ' + m.stateStr)"
```

The expected healthy state is one PRIMARY and two SECONDARY members. If election
is still in progress, wait and repeat the status command. The primary is not tied
to mongo1; mongo1 is simply the entry point used for this initialization command.

## Start the full system

```powershell
docker compose up -d --build
docker compose ps
```

The same full-system command can start containers on a fresh checkout, but it does
not initialize an empty replica set automatically. Record operations can return
503 until the explicit initialization step and election have completed.

## Available REST endpoints

| Method | Path | Success | Error responses |
|---|---|---|---|
| GET | /time | 200 with time and served_by | No database required |
| POST | /echo | 200 with original message | 400 for invalid/non-object JSON or missing message |
| POST | /records | 201 with id, exact text and served_by | 400 invalid input; 503 storage unavailable |
| GET | /records/{id} | 200 with id, exact text and served_by | 404 unknown id; 503 storage unavailable |

Examples below are commands for future manual verification, not recorded results.

Time:

```powershell
Invoke-RestMethod http://127.0.0.1:8080/time
```

Echo:

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8080/echo" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"message":"Hello"}'
```

Create a record:

```powershell
$record = Invoke-RestMethod `
    -Uri "http://127.0.0.1:8080/records" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"text":"Hello MongoDB"}'

$record
```

Read it back:

```powershell
Invoke-RestMethod "http://127.0.0.1:8080/records/$($record.id)"
```

Empty strings and Unicode text are supported. Each request reports the actual
handling container hostname. No record is stored in the API filesystem or in a
per-replica Python collection. Invalid or unknown record-id strings are looked up
as strings and return 404 when absent.

## Part B3 manual distribution check

The student will execute this after implementation review:

```powershell
1..30 | ForEach-Object {
    (Invoke-RestMethod http://127.0.0.1:8080/time).served_by
} | Group-Object | Select-Object Name, Count
```

At least two distinct API hostnames must be observed. An exact 10/10/10 split is
not required. No distribution result has been collected at this stage.

## Implementation validation

These commands check source/configuration and build, not functional acceptance:

```powershell
python -c "import ast; from pathlib import Path; ast.parse(Path('app/app.py').read_text(encoding='utf-8')); print('Python syntax OK')"
docker compose config --quiet
docker compose config
docker compose build api1
docker compose run --rm --no-deps api1 python -m pip check
```

The last command starts only a temporary dependency-check container, not Flask,
MongoDB or nginx. It does not create records or invoke HTTP endpoints.
The prepared Part C1 suite is described below; execution and subsequent Part C
work remain separate manual steps.

## Part C1 functional test preparation

The Part C1 suite is implemented; execution is a separate manual step. Its
expected-outcome catalogue is [tests/TEST_CASES.md](tests/TEST_CASES.md). Application runtime
requirements and pytest/requests requirements are kept separate.

Prepare a virtual environment from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/requirements.txt -r requirements-test.txt
```

The following commands are for the student to execute manually. Isolated storage
error tests do not require Docker or MongoDB; the client constructor and collection
operations are mocked before importing the actual Flask handlers:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_storage_errors.py -v
```

HTTP integration cases require the initialized and running stack described above.
They do not start it themselves. They default to http://127.0.0.1:8080. An optional
BASE_URL override must point to this application's nginx, not another project:

```powershell
$env:BASE_URL = 'http://127.0.0.1:8080'
.\.venv\Scripts\python.exe -m pytest tests/test_api.py -v
```

To save console output and export JUnit XML when running the complete suite:

```powershell
New-Item -ItemType Directory -Force .\logs | Out-Null
.\.venv\Scripts\python.exe -m pytest tests/test_api.py tests/test_storage_errors.py -v --junitxml=logs/part_c1.xml 2>&1 | Tee-Object -FilePath logs/part_c1_console.txt
$testExitCode = $LASTEXITCODE
Write-Host "pytest exit code: $testExitCode"
```

No result is claimed until these commands are run. The 14 logical cases expand to
18 pytest items because TC07 has five input variants. Every reading case creates
its own record. TC12 makes at most 12 GET requests seeking a different serving
replica and fails explicitly if none is observed. Test-created records remain in
MongoDB; no records or volumes are deleted. Isolated 503 checks demonstrate error
handling, not infrastructure failover. The Part C2 workload is described below.
No final test report is implemented; the Part C3 probe is described below.

## Part C2 load testing preparation

[tests/locustfile.py](tests/locustfile.py) follows the assignment: task weights 3:1
select GET /time with probability 75% and POST /records with probability 25%.
The observed finite-run ratio need not be exactly 75/25. Each user waits 0.1–0.5s
between tasks using the assignment's `between`; there are no other scenarios,
extra sleeps or background tasks. POST sends `{"text":"load"}`.

Every request uses Locust's HTTP client against nginx at http://127.0.0.1:8080.
Connect/read timeouts are 3s/10s. Only GET 200 and POST 201 are successful;
`catch_response=True` marks every other HTTP status as a failure. Redirects are
not followed, so an unexpected 3xx is also counted as a failure. Network errors
and timeouts are failures. This validates status codes, not response JSON content.
Locust is a testing dependency only; runtime requirements are unchanged.

Install testing dependencies in the virtual environment described above:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
```

The student should first confirm that this application's nginx is listening at
8080 and MongoDB is initialized. Run these commands **one at a time**, waiting for
each run to finish. Do not run pytest, other load generators or failure scenarios
concurrently. The commands below are for manual execution; they were not run while
preparing Part C2.

```powershell
New-Item -ItemType Directory -Force .\logs | Out-Null

.\.venv\Scripts\python.exe -m locust -f tests/locustfile.py --headless -u 10 -r 5 -t 60s --host http://127.0.0.1:8080 --csv logs/locust_10

.\.venv\Scripts\python.exe -m locust -f tests/locustfile.py --headless -u 50 -r 10 -t 60s --host http://127.0.0.1:8080 --csv logs/locust_50

.\.venv\Scripts\python.exe -m locust -f tests/locustfile.py --headless -u 100 -r 20 -t 60s --host http://127.0.0.1:8080 --csv logs/locust_100
```

Spawn rates are users per second. The 60s runtime includes ramp-up; it is not 60s
at the full user count after ramp-up. Keep that distinction when interpreting the
aggregate metrics. A repeated command overwrites files with the same CSV prefix;
retain any measurements you need before repeating it. Successful POSTs create
persistent records; this workload never deletes data.

## Load metrics and unchanged acceptance criteria

After manual execution, read each `logs/locust_<users>_stats.csv`, retaining both
endpoint rows and the Aggregated row. Other generated CSVs retain failure details,
exceptions and statistics history. For each level collect:

| Metric | CSV field / calculation |
|---|---|
| Request Count | Request Count |
| Failure Count | Failure Count |
| Median Response Time (p50), ms | Median Response Time |
| p95 Response Time, ms | 95% |
| Requests/s | Requests/s |
| Error Rate, % | 100 * Failure Count / Request Count; undefined if Request Count is zero |

Use the Aggregated row to compare against the existing specification targets:

| Requirement | Existing acceptance target |
|---|---|
| R37 | 10, 50 and 100 concurrent users; each run lasts 60s |
| R38 | Aggregate p95 <= 500ms at every healthy load level |
| R39 | Failed requests <= 1% at every healthy load level |
| R40 | At least 2 requests/s per user: 20 RPS at 10 users, 100 RPS at 50, 200 RPS at 100 |

These remain proposed laboratory acceptance targets, not measured results or
promises. spec.md is unchanged. R35's 30s recovery and R36's 7s storage-error
response target belong to later failure/timing verification, not these healthy
load runs. A zero exit code from Locust alone does not prove the latency or
throughput targets passed; compare the recorded metrics explicitly. More users
and higher throughput do not by themselves establish a saturation point.

No Locust process, load test, container restart, failure scenario, log, screenshot
or final report was generated during Part C2 preparation.

## Part C3 manual failure experiments

[tests/probe.py](tests/probe.py) continuously POSTs `{"text":"probe"}` through nginx
at http://127.0.0.1:8080/records. It waits 0.5s **after** each completed attempt
and uses a requests timeout of 6s. There are no retries or Docker commands in the
script. The interval between starts grows when a request is slow. requests' timeout
controls connect/read waiting; it is not a strict whole-request deadline.

Every line is flushed immediately. Request lines are JSON with UTC start and
response timestamps including milliseconds, HTTP status, latency_ms measured with
a monotonic clock, and served_by when present. For connection/timeout errors,
status and served_by are null; response_at records error completion rather than
receipt of an HTTP response. Error class and details are printed. 503 and transport
errors do not stop the loop. Only 201 counts as a successful creation; every other
HTTP status and requests exception counts as a failure. Redirects are not followed.

Ctrl+C stops the probe and prints a summary of successes, failures, HTTP counts,
HTTP errors grouped by status, and transport errors grouped by exception class.
An attempt interrupted by Ctrl+C before accounting has an unknown write outcome
and is excluded from completed counts. Probe-created records are retained.

The following commands are **manual instructions only**. Start with the initialized,
running stack described above; use two PowerShell terminals in the repository root.
Run one failure scenario at a time, with no concurrent load or pytest run. Preserve
existing evidence: use the output names below only if they are new; otherwise pick
unused names. No prior results should be overwritten.

### Scenario 1 stop one API replica

In terminal A, start the probe and retain its output:

```powershell
.\.venv\Scripts\python.exe -u tests/probe.py | Tee-Object -FilePath logs/probe_api_down.txt
```

Let several baseline requests complete. In terminal B, create a record to verify
that acknowledged data survives, then stop api2 and note the timestamp:

```powershell
$base = 'http://127.0.0.1:8080'
$savedRecord = Invoke-RestMethod -Uri "$base/records" -Method Post -ContentType 'application/json' -Body '{"text":"before API failure"}'
Get-Date -Format 'yyyy-MM-ddTHH:mm:ss.fffK'
docker compose stop api2
```

While api2 remains stopped, inspect reads and the serving hostnames. The probe
continues checking writes in terminal A:

```powershell
Invoke-RestMethod "$base/records/$($savedRecord.id)"
1..30 | ForEach-Object {
    (Invoke-RestMethod "$base/time").served_by
} | Group-Object | Select-Object Name, Count
Start-Sleep -Seconds 20
```

api2 should not answer while stopped; api1/api3 should continue serving. Record
any actual errors or latency spikes rather than assuming uninterrupted responses.
Restore api2, verify the old record and wait for more successful probe responses:

```powershell
docker compose start api2
Invoke-RestMethod "$base/records/$($savedRecord.id)"
docker compose ps
```

Press Ctrl+C in terminal A and retain the summary. Record baseline, stopped and
restored behavior separately. If a manual sequence is interrupted, explicitly
start api2 again before proceeding to the next scenario.

### Scenario 2 stop the current MongoDB primary

Start a new probe run in terminal A:

```powershell
.\.venv\Scripts\python.exe -u tests/probe.py | Tee-Object -FilePath logs/probe_primary_down.txt
```

In terminal B, save an acknowledged record and dynamically identify the primary.
Do not assume mongo1 is primary:

```powershell
$base = 'http://127.0.0.1:8080'
$savedRecord = Invoke-RestMethod -Uri "$base/records" -Method Post -ContentType 'application/json' -Body '{"text":"before primary failure"}'
$primaryAddress = docker compose exec -T mongo1 mongosh --quiet --eval 'db.hello().primary'
if ($LASTEXITCODE -ne 0) { throw 'Could not query the current primary' }
$primaryNode = ($primaryAddress.Trim() -split ':')[0]
if ($primaryNode -notin @('mongo1', 'mongo2', 'mongo3')) { throw 'Unexpected primary name' }
$primaryNode
Get-Date -Format 'yyyy-MM-ddTHH:mm:ss.fffK'
docker compose stop $primaryNode
```

Keep the old primary stopped for about 20s. Observe terminal A and manually read
the saved record during the interval; a temporary 503 is permitted. Determine
the new primary from a surviving member before restarting the old one:

```powershell
Invoke-RestMethod "$base/records/$($savedRecord.id)"
Start-Sleep -Seconds 20
$survivor = @('mongo1', 'mongo2', 'mongo3') | Where-Object { $_ -ne $primaryNode } | Select-Object -First 1
docker compose exec -T $survivor mongosh --quiet --eval 'db.hello().primary'
Invoke-RestMethod "$base/records/$($savedRecord.id)"
```

Restore the stopped member, then recheck data and member states:

```powershell
docker compose start $primaryNode
Invoke-RestMethod "$base/records/$($savedRecord.id)"
docker compose exec -T mongo1 mongosh --quiet --eval "rs.status().members.map(m => m.name + ' ' + m.stateStr)"
```

Allow synchronization to finish if needed, then press Ctrl+C in terminal A. If
interrupted, restore the exact node stored in $primaryNode. Record stop-command
start time, first error, errors by status, and first successful 201 after errors.
If no error was sampled, report that fact; do not invent a failure timestamp.
Use the saved GET responses to discuss reads and previously acknowledged data.
The POST probe alone does not continuously measure read availability or verify
every probe-created record's durability.

A normal stop can permit graceful primary stepdown and may produce no sampled
503. To study an abrupt crash separately, repeat a fresh run after restoration
and identify the current primary again, replacing only the stop command with
`docker compose kill --signal SIGKILL $primaryNode`; restore it with
`docker compose start $primaryNode`. Do not combine results from the two modes.
Election duration and error counts vary. R35's proposed recovery target is 30s;
R36's storage-error response target is 7s. These are targets, not observed results.

UTC probe timestamps use +00:00; Get-Date event timestamps include the local
offset. Compare them as instants, accounting for that offset. PowerShell may cancel
Tee-Object together with the child on Ctrl+C, so check that the final summary was
captured. If it was not, retain the request log and repeat a fresh run directly
with `.\.venv\Scripts\python.exe -u tests/probe.py` to view the summary in the console;
do not manufacture a missing summary or merge different runs' measurements.

No probe execution, container stop/start, outage, screenshot or report was performed
while preparing Part C3. Existing evidence and infrastructure are unchanged.

## Storage errors and limitations

The API reuses one MongoClient. Server selection is limited to 3000ms; connect,
socket and total operation timeouts are 1000ms, 4000ms and 5000ms respectively.
PyMongoError becomes `503 {"error":"storage unavailable"}`. Driver read/write
retries are disabled so later failure probes can observe interruption.

nginx uses Round Robin, passive failure detection and eligible upstream retries.
It preserves application 400/404/503 responses and does not enable replay of
already-sent non-idempotent POST requests. A failed POST may have an ambiguous
write outcome. Failover duration and error counts must be measured, not assumed.
If an API container is recreated with a new address, restart nginx to refresh
upstream DNS resolution.

The Flask development server is retained for this university lab. MongoDB has no
authentication or TLS and is not host-published. This is a local training setup,
not a public production deployment.

## Shutdown

```powershell
docker compose down
```

This stops this Compose project's containers and network while preserving its
MongoDB named volumes. Do not delete the volumes during ordinary shutdown or
manual verification: retained volumes hold the acknowledged records.
