# Test Report — Laboratory Work 5

**NoSQL, Fault Tolerance and Load Balancing**

- **Student:** Yevgenii Kurlykov
- **Group:** [to be filled in]
- **Tested service:** Flask REST API, specification version 4 (`spec.md`)
- **Environment:** Windows, PowerShell, Docker Compose project `lab5-parts-ab`; three Flask API replicas, nginx 1.27 on `127.0.0.1:8080`, three MongoDB 7 members in replica set `rs0` with majority write acknowledgement. Python 3.13.12, pytest 8.4.2, Locust 2.47.0.
- **Test date:** 27 November 2026 (local time, UTC+5). Probe timestamps are recorded in UTC and converted to local time in this report.

## 1. Test cases

Command (from the project root, with the virtual environment active):

```powershell
python -m pytest tests/ -v --junitxml=logs/pytest.xml | Tee-Object -FilePath logs/pytest.txt
```

HTTP integration requests use nginx. The two storage-error tests use isolated error injection, not an actual MongoDB outage. Each row below corresponds to a test case identifier in the pytest output. TC07 has five parameterizations.

| # | Requirement (spec.md) | Type | Input | Expected | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| TC01 | R1 | Functional | GET /time | 200, correctly formatted time | Assertions passed | PASS |
| TC02 | R1 | Functional | GET /time | 200; served_by is api1, api2 or api3 | Assertions passed | PASS |
| TC03 | R2 | Functional | POST /echo with a message | 200; original message preserved | Assertions passed | PASS |
| TC04 | R19 | Functional | POST /records with valid text | 201; UUID, original text and serving hostname | Assertions passed | PASS |
| TC05 | R20 | Functional | GET /records/{id} after creation | 200; matching id and text | Assertions passed | PASS |
| TC06 | R22 | Negative | POST /records without text | 400 | Assertions passed | PASS |
| TC07a | R23 | Negative | text = null | 400 | Assertions passed | PASS |
| TC07b | R23 | Negative | text = number | 400 | Assertions passed | PASS |
| TC07c | R23 | Negative | text = boolean | 400 | Assertions passed | PASS |
| TC07d | R23 | Negative | text = array | 400 | Assertions passed | PASS |
| TC07e | R23 | Negative | text = object | 400 | Assertions passed | PASS |
| TC08 | R21 | Negative | Malformed JSON in POST /records | 400 | Assertions passed | PASS |
| TC09 | R25 | Negative | GET /records/{unknown UUID} | 404 | Assertions passed | PASS |
| TC10 | R19, R20, R24 | Edge | Empty text; create and retrieve | 201, then 200; empty text preserved | Assertions passed | PASS |
| TC11 | R19, R20, R24 | Edge | Unicode text; create and retrieve | 201, then 200; exact text preserved | Assertions passed | PASS |
| TC12 | R20, R31 | Integration | Create a record, retrieve through a different API replica | 200; matching id/text and different serving hostname | Assertions passed | PASS |
| TC13 | R26 | Failure (isolated) | Inject MongoDB insertion error | 503; storage unavailable JSON | Assertions passed | PASS |
| TC14 | R26 | Failure (isolated) | Inject MongoDB lookup error | 503; storage unavailable JSON | Assertions passed | PASS |

**Result:** 18 passed, 0 failed, 0 skipped, in 1.04 seconds (14 distinct case IDs, 18 executions). The JUnit XML also records 18 tests, zero errors and zero failures. The console and XML establish the assertion outcomes; they do not contain full HTTP response bodies or timing for each database operation.

Evidence: [`logs/pytest.txt`](logs/pytest.txt), [`logs/pytest.xml`](logs/pytest.xml). Repeatable scripts: `tests/test_api.py`, `tests/test_storage_errors.py`.

## 2. Load tests

Tool: Locust 2.47.0, headless mode, through nginx. Workload defined in `tests/locustfile.py`: weighted GET /time and POST /records (3:1), with a 0.1–0.5 s think time. Each level ran separately for a configured 60 seconds, including ramp-up. Commands:

```powershell
python -m locust -f tests/locustfile.py --headless -u 10 -r 5 -t 60s --host http://127.0.0.1:8080 --csv logs/locust_10
python -m locust -f tests/locustfile.py --headless -u 50 -r 10 -t 60s --host http://127.0.0.1:8080 --csv logs/locust_50
python -m locust -f tests/locustfile.py --headless -u 100 -r 20 -t 60s --host http://127.0.0.1:8080 --csv logs/locust_100
```

The following values are from the final aggregate Locust console summaries, not instantaneous throughput samples. The specification defines proposed acceptance targets R38 (p95 <= 500 ms), R39 (error rate <= 1%) and R40 (RPS >= 2 per configured user). R37 specifies the three levels and measurement set.

| Users | Duration | Requests | Failures | RPS | Median, ms | p95, ms | Errors, % | Target from spec.md (p95 / errors / RPS) | Pass/Fail |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 10 | 60 s | 1,871 | 0 | 31.46 | 5 | 17 | 0.00 | <=500 ms / <=1% / >=20 | PASS |
| 50 | 60 s | 9,159 | 0 | 154.02 | 6 | 22 | 0.00 | <=500 ms / <=1% / >=100 | PASS |
| 100 | 60 s | 18,484 | 0 | 310.71 | 6 | 26 | 0.00 | <=500 ms / <=1% / >=200 | PASS |

Total: 29,514 completed requests, zero reported failures; all three runs exited with code 0. Each numerical performance target passed.

### Per-endpoint results

| Users | Method/path | Requests | Failures | RPS | Median, ms | p95, ms | Max, ms |
|---:|---|---:|---:|---:|---:|---:|---:|
| 10 | GET /time | 1,421 | 0 | 23.90 | 4 | 12 | 120 |
| 10 | POST /records | 450 | 0 | 7.57 | 9 | 32 | 155 |
| 50 | GET /time | 6,831 | 0 | 114.87 | 5 | 17 | 1,077 |
| 50 | POST /records | 2,328 | 0 | 39.15 | 9 | 36 | 1,112 |
| 100 | GET /time | 13,806 | 0 | 232.08 | 5 | 21 | 172 |
| 100 | POST /records | 4,678 | 0 | 78.64 | 9 | 39 | 206 |

At 100 users the system processed approximately 9.88 times the throughput of the 10-user run. Aggregate median latency increased from 5 to 6 ms, p95 from 17 to 26 ms. The POST p95 was higher than GET at every level, consistent with the extra database and majority-acknowledgement work. This comparison does not isolate replication latency from other overheads.

At 50 users, rare latency spikes affected both endpoints (aggregate maximum 1,112 ms, p99 84 ms). At 100 users the aggregate maximum was 206 ms and p99 75 ms. The spikes did not violate the aggregate p95 target. Their cause cannot be established without resource and component timing data. No saturation point was observed: throughput continued to increase approximately proportionally to user count. These are small-payload, single-host, closed-workload results, not production capacity limits.

Evidence: Locust terminal output from the three runs. Commands requested CSV output under `logs/locust_10*`, `logs/locust_50*`, and `logs/locust_100*`. Retain the generated CSV files and screenshots with the submission; individual CSV files were not supplied for this report, so their contents have not been independently cross-checked.

## 3. Fault tolerance & load balancing

### 3.1 Healthy request distribution (R32)

Thirty requests to GET /time through nginx:

```powershell
1..30 | ForEach-Object { (Invoke-RestMethod http://127.0.0.1:8080/time).served_by } | Group-Object | Select-Object Name, Count
```

| Replica | Responses | Share |
|---|---:|---:|
| api1 | 10 | 33.33% |
| api2 | 10 | 33.33% |
| api3 | 10 | 33.33% |
| Total | 30 | 100% |

**PASS:** all three replicas responded; the requirement is at least two. The equal split is consistent with nginx Round Robin. Evidence: [`logs/distribution.txt`](logs/distribution.txt).

### 3.2 Scenario 1 — stopping api2 (R33)

A continuous POST /records probe was run while api2 was stopped and restarted. The probe sent requests with a 0.5 s pause after completion and logged timestamps, status, latency and serving hostname.

```powershell
# Terminal 1
python -u tests/probe.py | Tee-Object -FilePath logs/probe_api_down.txt
# Terminal 2
docker compose stop api2
docker compose start api2
```

| Metric | Observed |
|---|---:|
| Total POST responses | 421 |
| HTTP 201 | 421 |
| HTTP or transport failures | 0 |
| Median latency | 11.768 ms |
| Maximum latency | 1,036.067 ms |
| Requests taking more than 1 s | 7 |
| Total responses from api1 / api2 / api3 | 156 / 108 / 157 |

The last api2 response before its absence completed at 01:34:02.884; its next response completed at 01:35:01.586 (local time). The gap between these responses was 58.702 s. During the intervening 99 probe responses, api1 served 49, api3 served 50 and api2 served none; all were HTTP 201. The exact stop and start command timestamps for this scenario were not supplied, so the 58.702 s gap is an observed absence interval, not an exact container downtime measurement.

The seven approximately one-second delays are consistent with the configured 1 s nginx connection timeout and passive failure detection (`max_fails=1`, `fail_timeout=5s`), followed by routing to another upstream. This is a plausible explanation, not a verified nginx error-log diagnosis. After recovery, api2 answered again.

**Result:** PASS for observed write availability and redistribution; R33 as a whole is partially evidenced because the supplied probe does not record GET /records during the api2 outage or a separate stopped-window 30-request GET /time distribution. Do not interpret the write result as proof of every read operation.

Evidence: [`logs/probe_api_down.txt`](logs/probe_api_down.txt).

### 3.3 Scenario 2 — stopping the MongoDB primary (R28, R34, R35)

Initial replica-set status:

| Member | Before failure | While mongo1 was stopped |
|---|---|---|
| mongo1:27017 | PRIMARY | Not reachable/healthy |
| mongo2:27017 | SECONDARY | PRIMARY |
| mongo3:27017 | SECONDARY | SECONDARY |

The actual primary, mongo1, was stopped with `docker compose stop $primary`; no manual promotion was used. The surviving members elected mongo2 automatically. The old primary was later restarted.

```powershell
# Terminal 1
python -u tests/probe.py | Tee-Object -FilePath logs/probe_primary_down.txt
# Terminal 2 (with the current primary identified)
$primary = (docker compose exec -T mongo1 mongosh --quiet --eval "db.hello().primary").Trim().Split(":")[0]
docker compose stop $primary
# Inspect a surviving member and perform integrity checks before restarting.
docker compose start $primary
```

All times below are local (UTC+5), 27 November 2026. Probe response times refer to completion, not request initiation.

| Event | Time / observed result |
|---|---|
| Stop command initiated | 01:37:50.713 |
| Stop command completed | 01:37:53.084 |
| First HTTP 503 | Not observed |
| Number of HTTP errors / transport errors | 0 / 0 |
| First successful response after stop completion | 01:37:53.163 (201; request started at 01:37:52.636) |
| First successful request initiated after stop completion | Started 01:37:53.663; completed 01:37:53.677 (201) |
| Restart command initiated | 01:40:00.764 |
| Restart command completed | 01:40:02.101 |

Measured intervals:

- Stop command duration: 2.371 s.
- First successful response after stop completion: 0.079 s after completion, or 2.450 s after stop-command initiation. The request was already in progress when the stop command finished.
- First successful request initiated entirely after stop completion: completed 0.593 s after stop completion, or 2.964 s after stop-command initiation. Both observations are below the proposed 30 s recovery target.
- Time between stop completion and restart initiation: 127.680 s.
- 245 successful probe requests started and completed within that stopped interval.
- Total recorded POST responses: 361; all HTTP 201; median 12.999 ms; maximum 527.109 ms. No failure responses or transport errors appear in the supplied request log; there is no final summary line in this file.

No client-visible write outage was detected at the probe's sampling rate. The 79 ms and 2.450 s observations are not exact MongoDB election durations. The largest observed request latency (527.109 ms) occurred around the stop completion. Graceful shutdown and driver server selection can account for successful requests despite a leader change; the exact internal election timing was not measured.

### Data integrity and recovery

A newly created record with text `Created after automatic failover` was read through api2 before mongo1 was restarted. After restart, both the pre-failure record (`MongoDB failover integrity test`) and the post-failover record were successfully retrieved through api1 with their original identifiers and text:

| Record | ID | Confirmed observation |
|---|---|---|
| Pre-failure control | `1d4064db-65a7-448b-8af7-a1a179c9c167` | Read after restart; original text preserved |
| Post-failover control | `6b1a2f00-7172-4cd9-8fed-f92495914cb0` | Read while mongo1 was stopped, and again after restart; original text preserved |

The screenshots confirm automatic election of mongo2 and the restart of mongo1. The supplied screenshots do not show a post-restart `rs.status()` output or the pre-failure control record being read during the outage; those specific observations remain unverified in this report.

**Result:** R34 PASS (automatic election), R35 recovery timing and observed record integrity PASS, with the above limits on read evidence. R36 (live JSON 503 within 7 s when storage is unavailable) is not verified by this scenario, because no 503 occurred. The isolated tests in Section 1 confirm R26 error mapping, not the live timing target.

Evidence: [`logs/primary_timeline.txt`](logs/primary_timeline.txt), [`logs/probe_primary_down.txt`](logs/probe_primary_down.txt), [`screenshots/a1-mongo.png`](screenshots/a1-mongo.png), [`screenshots/mongo_new_primary.png`](screenshots/mongo_new_primary.png), [`screenshots/mongo_recovered.png`](screenshots/mongo_recovered.png).

### CAP explanation

The system uses majority-acknowledged writes and a primary-directed read path. In a three-member voting replica set, two members form a majority; a minority cannot acknowledge majority writes. When a primary is unavailable, the remaining connected majority can elect a new primary, after which writes can resume. During an election, writes may wait or fail rather than be acknowledged without a suitable primary and majority. This favors consistency over continuous write availability under a partition (the CP trade-off for this configuration).

Here, the role transition is demonstrated by the MongoDB status screenshots and the successful writes while mongo1 remained stopped. The absence of 503s means no write unavailability was observed by the client, not that MongoDB guarantees uninterrupted writes or that CAP is violated. A graceful single-node stop is not a full network-partition experiment; the results do not establish linearizability, nor availability under loss of a majority or host failure.

## 4. Conclusions & recommendations

### Findings and bottlenecks

All 18 executed test instances passed. Healthy-load testing completed 29,514 requests without errors, meeting R38–R40 at all three levels. The two failure probes added 782 successful POST responses, giving 30,296 successful recorded load/probe requests in total, excluding the separate functional and manual checks. nginx distributed requests equally under healthy conditions and continued routing writes when api2 was absent. MongoDB automatically elected mongo2 after mongo1 was stopped.

The record-write path is consistently slower than GET /time: at 100 users, p95 was 39 ms versus 21 ms. Majority replication and database access are plausible contributors. During API failure, intermittent connection attempts to the unavailable upstream are a more direct candidate for the observed one-second delays. No throughput bottleneck or saturation point was established in the healthy tests. Without CPU, memory, disk and upstream timing measurements, it would be incorrect to identify a particular resource as the proven limiting factor.

### Prioritized recommendations

1. **Reduce failure-path latency.** Tune nginx passive failure detection and upstream connection timeout based on measured behavior; consider readiness-aware routing if the deployment grows. Preserve safe retry behavior for non-idempotent requests. Expected impact: fewer approximately one-second response spikes during a replica outage. Re-test Scenario 1 with timestamped GET/POST probes, exact stop/start events, upstream timing logs and distributions before/during/after failure; compare error rate and p95/p99/max latency against the baseline.
2. **Improve API runtime and measure capacity.** Replace the Flask development server with a properly configured WSGI server such as Gunicorn in the Linux containers, while retaining the same endpoint behavior and majority write concern. Collect per-container CPU, RAM, disk and database operation metrics. Expected impact: more predictable concurrency and an evidence-based capacity estimate; improvement is not guaranteed until tested. Repeat the same 10/50/100-user workloads and add higher levels incrementally until throughput plateaus or an acceptance target fails. Compare per-endpoint p95/p99 and RPS, and repeat MongoDB failover and data-integrity checks to detect regressions.

### Verification limitations and remaining evidence

- R3 (negative /echo), the non-object request-body variants of R23, the unknown non-UUID path case of R25, R29 (repeated initialization) and the full container-recreation persistence scenario in R30 are not independently established by the supplied evidence. The observed single-node failure persistence is a narrower check.
- R27 majority acknowledgement and R41 port/service configuration are specified in version 4; an independent source/configuration inspection was not performed for this report.
- R33 read availability during the API outage and R36 live unavailable-storage response timing remain unverified as described above. A read/write probe or targeted storage-unavailability test can close those gaps if required. A sudden-primary-crash run is optional; it would be a separate experiment, not a replacement for the genuine graceful-stop results.
- Include the original Locust CSVs, required Docker Compose inventory screenshot, healthy distribution screenshot and final Locust screenshots in the archive. The supplied three MongoDB screenshots are genuine console captures; the other screenshots and CSVs were not supplied for this review. Fill in the group before submission.

The report uses observed results only. No missing measurement, response, failure count or election timestamp has been invented.
