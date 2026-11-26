# Part C1 test case catalogue

Status: implementation prepared, not executed. This catalogue contains expected
outcomes only; it does not contain actual results or Pass/Fail verdicts.
Requirement identifiers refer to specification version 4 in [spec.md](../spec.md).

| Case | Requirement | Type | Input | Expected result |
|---|---|---|---|---|
| TC01 | R1 | Functional | GET /time | 200; valid date/time in YYYY-MM-DD HH:MM:SS format |
| TC02 | R1 | Integration | GET /time | 200; served_by is api1, api2 or api3 |
| TC03 | R2 | Functional | POST /echo with a unique message | 200; exact original message |
| TC04 | R19 | Functional | POST /records with unique string text | 201; canonical UUID, exact text, valid served_by; no _id exposed |
| TC05 | R20 | Integration | Create own record, then GET its id | 200; exact created id/text, valid served_by |
| TC06 | R22 | Negative | POST /records with {} | 400; specified validation error JSON |
| TC07 | R23 | Negative | POST /records with text = null, number, boolean, array or object | 400; specified validation error JSON for every variant |
| TC08 | R21 | Negative | POST /records with malformed JSON and JSON content type | 400; specified validation error JSON |
| TC09 | R25 | Negative | GET /records/{fresh random UUID} | 404; record not found JSON |
| TC10 | R19, R20, R24 | Boundary | Create and read text = empty string | 201 then 200; empty string preserved |
| TC11 | R19, R20, R24 | Boundary / functional | Create and read Russian, Kazakh and English text, including a newline | 201 then 200; exact original Unicode content |
| TC12 | R20, R31 | Integration | Create record, then at most 12 GETs through nginx | 200 and exact data from at least one hostname different from creator; explicit failure if not observed |
| TC13 | R26 | Isolated storage error | Mock insert_one to raise PyMongoError; POST /records | 503; exact {"error":"storage unavailable"}; insert attempted once |
| TC14 | R26 | Isolated storage error | Mock find_one to raise PyMongoError; GET /records/{UUID} | 503; exact {"error":"storage unavailable"}; correct _id lookup attempted |

There are 14 logical cases. TC07 has five parameter variants, so pytest will
expand the implementation to 18 test items when the student runs it. This is a
static count, not an execution result.

## Approach and boundaries

HTTP cases use requests against BASE_URL, default http://127.0.0.1:8080, with
3s connect and 10s read timeouts. The student must first start the correct nginx
stack and initialize MongoDB. There is no automatic startup, retry of failed POSTs,
readiness skip or Docker manipulation. Wrong origin or an unavailable stack causes
visible failures rather than fabricated successful results.

Each read case creates its own record. UUID-based text identifies ordinary create
cases; empty and Unicode cases use deliberately fixed boundary content but receive
new server-generated record ids. The fresh random UUID in TC09 is assumed absent;
UUID collisions are negligible. No test deletes existing or newly created data.
Successful creates remain in MongoDB after a run. Tests do not depend on order.

TC12 does not assume Round Robin order or perform the 30-request distribution
experiment. It observes a different reader among a bounded number of requests.
It demonstrates cross-replica sharing for the observed pair, not coverage of all
replica combinations or proof of every aspect of statelessness in R31.

Isolated cases replace pymongo.MongoClient before importing the real app module,
then patch the actual collection operations used by its handlers. They use Flask's
test client, never connect to MongoDB, and do not depend on BASE_URL. The mock and
environment changes are restored after each case. These cases validate application
error handling only; they are not real network-failure, election, timing or
majority-write durability evidence. Those checks belong to later experiments.

No pytest collection/execution, HTTP requests, logs, screenshots, load tests or
infrastructure failure experiments were run while preparing this catalogue.
