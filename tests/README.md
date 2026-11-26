# Preparation checks

Run the existing REST image smoke check after building it:

```powershell
docker build --progress plain -t distributed-systems:lab5-preparation ./app
python tests/check_preparation.py
```

The checker launches the image with its original CMD in a temporary container with
`--network none`, no published ports, a local S3 endpoint and placeholder credentials.
It removes only its own container in `finally`. The host only needs Python's
standard library. It verifies baseline HTTP contracts and storage-unavailable
responses; it does not verify successful S3/Redis operations. A separate diagnostic
records the inherited `/echo` array-payload defect without counting it as a pass.
Evidence is written under `logs/preparation/`. No Lab 5 record endpoints, cluster,
balancer, load tests or fault experiments are implemented at this stage.
