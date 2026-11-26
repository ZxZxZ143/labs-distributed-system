"""Bounded smoke check of the unchanged Lab 4 API, without external networking.

Uses the image's original Dockerfile CMD. No MongoDB, nginx, load tests or
failure experiments are deployed. Captured responses are preparation evidence.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]

CLIENT = r"""
import json
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

base = 'http://127.0.0.1:5000'
deadline = time.monotonic() + 30
while True:
    try:
        with urlopen(base + '/time', timeout=2) as response:
            response.read()
        break
    except (URLError, TimeoutError):
        if time.monotonic() >= deadline:
            raise
        time.sleep(.25)


def request(method, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(base + path, data=data, method=method,
                  headers={'Content-Type': 'application/json'})
    try:
        response = urlopen(req, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read().decode()
        try:
            body = json.loads(raw)
        except ValueError:
            body = raw
        return {'method': method, 'path': path, 'status': response.code, 'body': body}


cases = []
checks = [
    ('GET', '/time', None, 200),
    ('POST', '/echo', {'message': 'preparation smoke'}, 200),
    ('POST', '/echo', {}, 400),
    ('POST', '/files', {}, 400),
    ('GET', '/files/not-a-uuid', None, 400),
    ('GET', '/counter?from=invalid', None, 400),
    ('GET', '/counter?from=primary', None, 503),
    ('GET', '/counter?from=replica', None, 503),
    ('POST', '/files', {'content': 'local unavailable storage'}, 503),
]
for method, path, payload, expected in checks:
    row = request(method, path, payload)
    row['expected_status'] = expected
    row['passed'] = row['status'] == expected
    if path == '/time':
        row['passed'] = row['passed'] and isinstance(row['body'].get('time'), str) and row['body'].get('served_by') == 'lab5-preparation'
    if path == '/echo' and expected == 200:
        row['passed'] = row['passed'] and row['body'] == payload
    cases.append(row)

# This inherited wrong-shape payload is diagnostic only: do not hide or fix it
# during the preparation-only stage.
diagnostic = request('POST', '/echo', ['message'])
diagnostic['note'] = 'Inherited input-validation diagnostic; 400 would be preferable. Not counted as a passing contract check.'
print(json.dumps({'checks': cases, 'diagnostics': [diagnostic],
                  'passed': all(case['passed'] for case in cases)}, indent=2))
"""


def command(args, timeout=60, include_stderr=False):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=timeout)
    if result.returncode:
        raise RuntimeError("Command failed: " + " ".join(args) + "\n" + result.stdout + result.stderr)
    return result.stdout + (result.stderr if include_stderr else "")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', default='distributed-systems:lab5-preparation')
    args = parser.parse_args()
    logs = ROOT / 'logs' / 'preparation'
    logs.mkdir(parents=True, exist_ok=True)
    name = 'lab5-preparation-' + uuid.uuid4().hex[:10]
    started = False
    try:
        command(['docker', 'run', '-d', '--name', name, '--hostname', 'lab5-preparation',
                 '--network', 'none',
                 '-e', 'S3_ENDPOINT=http://127.0.0.1:9000',
                 '-e', 'AWS_ACCESS_KEY_ID=local-training-only',
                 '-e', 'AWS_SECRET_ACCESS_KEY=local-training-only',
                 '-e', 'AWS_EC2_METADATA_DISABLED=true',
                 '-e', 'AWS_CONFIG_FILE=/dev/null',
                 '-e', 'AWS_SHARED_CREDENTIALS_FILE=/dev/null', args.image])
        started = True
        raw = command(['docker', 'exec', name, 'python', '-c', CLIENT], timeout=90)
        summary = json.loads(raw)
        summary['timestamp_utc'] = datetime.now(timezone.utc).isoformat()
        summary['image'] = args.image
        summary['isolation'] = 'Docker network none; no host ports; local-only placeholder credentials'
        summary['scope'] = 'Baseline smoke checks only; successful S3/Redis operations are not verified'
        (logs / 'smoke.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
        (logs / 'container.txt').write_text(command(['docker', 'logs', name], include_stderr=True), encoding='utf-8')
        (logs / 'packages.txt').write_text(command(['docker', 'exec', name, 'python', '-m', 'pip', 'freeze']), encoding='utf-8')
        print(json.dumps(summary, indent=2))
        return 0 if summary['passed'] else 1
    finally:
        if started:
            command(['docker', 'rm', '-f', name])


if __name__ == '__main__':
    sys.exit(main())
