# Laboratory Work 5 preparation

This branch contains only the preparation stage for Laboratory Work 5, NoSQL,
Fault Tolerance and Load Balancing. The existing Lab 4 Flask REST service is
preserved. MongoDB, nginx, additional API replicas, new record endpoints, load
tests and fault experiments have not been implemented in this local branch.

See [the preparation report](docs/LAB5_PREPARATION.md) for branch selection,
repository findings, real build and smoke results, issues and deployment readiness.
The current [specification](spec.md) is version 3, inherited from Lab 4. Its
requirement identifiers R1–R18 remain unchanged. Version 4 belongs to a later stage.

## Selected baseline

The local `lab5` branch starts from `lab4` at `31bed4a`. It includes the Lab 3
Dockerfile and `/time` response with `served_by`, plus Lab 4 file and counter APIs.
No earlier branch has been modified. The existing remote-tracking `origin/lab5`
contains an older, completed experiment; it is intentionally not merged, reset,
or pushed during this preparation-only stage. Do not pull it into this branch.

## Repository layout

```text
app/                    Existing Flask source, requirements and Dockerfile
  .dockerignore         Excludes local caches and environment files from the image
tests/                  Preparation-only smoke checker and instructions
logs/
  preparation/          Actual environment, build and smoke evidence
  E1.txt ... E4.txt      Historical Lab 4 experiment logs
screenshots/            Preserved historical images and evidence policy
docs/
  LAB5_PREPARATION.md    Preparation report
spec.md                 Lab 4 contract v3; stable requirement numbers
docker-compose.yml     Existing Lab 4 RustFS and Redis dependencies
k8s/                    Historical Lab 3 manifests
exp/                    Historical Lab 4 scripts
broker.py, consumer.py,
producer.py             Historical queue examples
```

## Build and bounded verification

Docker Engine, Docker Compose and Python must be available. From the repository root:

```powershell
docker compose config --quiet
docker build --progress plain -t distributed-systems:lab5-preparation ./app
python tests/check_preparation.py
```

The checker starts the existing Dockerfile CMD in a temporary container with
`--network none` and no published ports. It uses a loopback S3 endpoint and
placeholder training credentials solely to configure the inherited SDK. AWS is
not accessed. It checks `/time`, `/echo`, input-validation responses and expected
503 responses for absent local S3/Redis dependencies. It then removes its own
container. Successful file storage, counter increments and replication are not
verified by this isolated smoke check.

The array payload `["message"]` to `/echo` is a separate inherited defect diagnostic
and is recorded as HTTP 500, not counted as a passing input-validation test.
Original command output and exact installed image packages are in `logs/preparation/`.

## Existing Lab 4 environment

The current `docker-compose.yml` starts RustFS and Redis primary/replica only;
it does not start the Flask API. Existing running dependencies were left intact.
If a legacy local run is needed, configure the existing API explicitly:

```powershell
# This block is the legacy Lab 4 launch, not the future Lab 5 deployment.
docker compose up -d
$env:S3_ENDPOINT = 'http://127.0.0.1:9000'
$env:AWS_ACCESS_KEY_ID = 'lab4user'
$env:AWS_SECRET_ACCESS_KEY = 'lab4password'
$env:AWS_EC2_METADATA_DISABLED = 'true'
$env:REDIS_HOST = '127.0.0.1'
$env:REDIS_PRIMARY_PORT = '16379'
$env:REDIS_REPLICA_PORT = '16380'
python -m pip install -r app/requirements.txt
python app/app.py
```

The keys above are public local-training values from the existing RustFS setup,
not cloud credentials. `/time` is then available at `http://127.0.0.1:5000/time`.
The successful storage path still depends on the legacy services' health and roles.
Running this legacy setup was not part of the isolated preparation smoke check.
Do not run historical `exp/` scripts during preparation: they mutate Redis state.

## Next stage boundary

Reuse the Flask image, endpoint contracts, hostname response, environment-based
configuration and specification identifiers. Keep legacy S3, Redis, queue and
Kubernetes materials for reference; they are not required in the default future
Lab 5 environment. The next stage will need a separate local Compose design,
MongoDB 7 replica-set configuration and v4 requirements before new API behavior.
Check memory headroom before starting that stack. Preparation stops here.
