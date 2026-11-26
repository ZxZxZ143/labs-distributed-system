"""Part C2 workload; run manually through nginx using the documented --host."""
from locust import HttpUser, task, between


class ApiUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(3)
    def get_time(self):
        with self.client.get(
            "/time", timeout=(3, 10), allow_redirects=False, catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected HTTP 200, got {response.status_code}")

    @task(1)
    def create_record(self):
        with self.client.post(
            "/records", json={"text": "load"}, timeout=(3, 10),
            allow_redirects=False, catch_response=True
        ) as response:
            if response.status_code != 201:
                response.failure(f"Expected HTTP 201, got {response.status_code}")
