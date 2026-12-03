"""Disposable MySQL/Docker acceptance. Credentials are read from local files, never printed."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from secrets import token_urlsafe

import httpx
from dotenv import dotenv_values
from cryptography.fernet import Fernet

from mock_provider import start_server

ROOT = Path(__file__).resolve().parents[1]


def docker(*args, check=True):
    result = subprocess.run(["docker", *args], cwd=ROOT, capture_output=True, text=True)
    if check and result.returncode:
        raise RuntimeError("Docker command failed: " + " ".join(args[:2]) + "\n" + result.stderr[-1200:])
    return result.stdout.strip()


def wait_for(predicate, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            value = predicate()
            if value:
                return value
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        time.sleep(0.5)
    raise RuntimeError("Acceptance deadline exceeded")


def write_env(path, values):
    fd = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write("\n".join(f"{key}={value}" for key, value in values.items()) + "\n")


def stop_process(container, name):
    code = """import os
needle = b'crewai-base\\x00' + os.environ['TEST_PROCESS'].encode() + b'\\x00'
found = []
for pid in os.listdir('/proc'):
    if not pid.isdigit():
        continue
    try:
        cmd = open('/proc/'+pid+'/cmdline','rb').read()
        if needle in cmd:
            found.append(int(pid))
    except (FileNotFoundError, PermissionError):
        pass
assert len(found) == 1, found
os.kill(found[0], 15)
"""
    docker("exec", "-e", f"TEST_PROCESS={name}", container, "python", "-c", code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-container", default="crewai-base-test-db")
    parser.add_argument("--db-env", default=".env.smoke-db")
    parser.add_argument("--root-image", default="crewai-base:local")
    parser.add_argument("--prefix-image", default="crewai-base:prefix")
    parser.add_argument(
        "--keep", action="store_true", help="keep test containers and provider alive for browser review"
    )
    parser.add_argument("--report", default="docs/reports/docker-results.json")
    args = parser.parse_args()
    db_env = dotenv_values(ROOT / args.db_env)
    app_env = {"APP_SECRET_KEY": Fernet.generate_key().decode(), "MYSQL_USER": "crewai_base"}
    server = start_server()
    provider_port = server.server_address[1]
    resources = []
    report = []
    try:
        for prefix, image, port, suffix in [
            ("/", args.root_image, 18088, "root"),
            ("/crewai/", args.prefix_image, 18089, "prefix"),
        ]:
            database = f"crewai_base_smoke_{suffix}"
            container = f"crewai-base-smoke-{suffix}"
            if docker("ps", "-aq", "--filter", f"name=^{container}$"):
                raise RuntimeError(f"Existing test container {container}; clean it explicitly before rerun")
            # Only the named, newly created smoke databases are touched.
            sql = f"CREATE DATABASE IF NOT EXISTS {database} CHARACTER SET utf8mb4; GRANT ALL ON {database}.* TO 'crewai_base'@'%';"
            docker(
                "exec",
                args.db_container,
                "sh",
                "-c",
                'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -e "$1"',
                "sh",
                sql,
            )
            env_path = ROOT / f".env.smoke-{suffix}"
            bootstrap, password = token_urlsafe(32), token_urlsafe(24)
            values = {
                **app_env,
                "MYSQL_IP": "host.docker.internal",
                "MYSQL_PORT": "33071",
                "MYSQL_DATABASE": database,
                "MYSQL_PASSWORD": db_env["MYSQL_PASSWORD"],
                "API_PORT": "8000",
                "DATA_DIR": "/app/data",
                "UPLOAD_DIR": "/app/uploads",
                "BOOTSTRAP_TOKEN": bootstrap,
                "COOKIE_SECURE": "false",
                "TRUSTED_HOSTS": "localhost,127.0.0.1",
            }
            write_env(env_path, values)
            volumes = [f"{container}-data", f"{container}-uploads"]
            cmd = [
                "run",
                "-d",
                "--name",
                container,
                "--env-file",
                str(env_path),
                "--add-host=host.docker.internal:host-gateway",
                "-p",
                f"127.0.0.1:{port}:8080",
            ]
            for volume, target in zip(volumes, ["/app/data", "/app/uploads"]):
                cmd += ["-v", f"{volume}:{target}"]
            cmd += [image]
            docker(*cmd)
            resources.append((container, volumes))
            base = f"http://127.0.0.1:{port}{prefix}api/v1"
            client = httpx.Client(
                base_url=base, headers={"X-Requested-With": "crewai-base"}, timeout=90, trust_env=False
            )
            wait_for(lambda: client.get("/health").status_code == 200)
            assert client.get("/auth/status").json()["configured"] is False, "Smoke database must be fresh"
            response = client.post(
                "/auth/setup",
                json={"username": "smoke_admin", "password": password, "bootstrap_token": bootstrap},
            )
            assert response.status_code == 200, response.text
            assert f"Path={prefix}" in response.headers["set-cookie"]
            assert client.get("/files").status_code == 200
            profile = client.post(
                "/models",
                json={
                    "name": "本地模拟模型（验收用）",
                    "model": "test-model",
                    "base_url": f"http://host.docker.internal:{provider_port}/v1",
                    "api_key": "synthetic-only",
                    "timeout_seconds": 5,
                    "input_price": 1.0,
                    "output_price": 2.0,
                },
            ).json()
            assert "id" in profile, profile
            assert client.post(f"/models/{profile['id']}/test").status_code == 200
            assert (
                client.put(
                    "/models/bindings/document_summary", json={"profile_id": profile["id"]}
                ).status_code
                == 200
            )
            file = client.post(
                "/files", files={"file": ("source.md", "# Framework\nA reusable Web framework.".encode())}
            ).json()
            run = client.post("/runs", json={"title": "Docker 完整链路验收", "file_ids": [file["id"]]}).json()
            assert "id" in run, run

            def completed():
                row = client.get(f"/runs/{run['id']}").json()
                return row if row["status"] in {"succeeded", "failed", "interrupted"} else None

            done = wait_for(completed, 90)
            assert done["status"] == "succeeded", done.get("error")
            assert done["result"]["key_points"] and done["markdown"]
            events = client.get(f"/runs/{run['id']}/events").text
            assert "event: done" in events and "运行完成" in events
            event_ids = [int(line[4:]) for line in events.splitlines() if line.startswith("id: ")]
            resumed = client.get(
                f"/runs/{run['id']}/events", headers={"Last-Event-ID": str(event_ids[-2])}
            ).text
            assert "运行完成" in resumed and "输入已准备" not in resumed
            report_usage = client.get("/usage").json()
            assert report_usage["total_calls"] == 2 and report_usage["known_cost"] > 0
            assert client.get("/system/worker").json()["alive"]
            assert docker("exec", container, "id", "-u") == "10001"
            docker("exec", container, "crewai-base", "healthcheck")
            docker("exec", container, "/opt/venv/bin/alembic", "check")
            with httpx.Client(timeout=10, trust_env=False) as anonymous:
                html = anonymous.get(f"http://127.0.0.1:{port}{prefix}runs/{run['id']}")
                assert html.status_code == 200 and 'id="app"' in html.text
                import re

                asset = re.search(r'src="([^"]+assets/[^"]+\.js)"', html.text).group(1)
                assert asset.startswith(prefix)
                assert anonymous.get(f"http://127.0.0.1:{port}{asset}").status_code == 200
                assert anonymous.get(base + "/files").status_code == 401
                assert anonymous.get(base + f"/files/{file['id']}/download").status_code == 401
            docker("stop", container)
            docker("rm", container)
            docker(*cmd)
            wait_for(lambda: client.get("/health").status_code == 200)
            assert client.get(f"/runs/{run['id']}").json()["result"] == done["result"]
            assert client.get(f"/files/{file['id']}/download").status_code == 200
            wait_for(lambda: client.get("/system/worker").json()["alive"])
            # Stop API independently while Worker runs a slow synthetic model: browser/API is not the executor.
            slow_profile = {**profile, "model": "slow-test-model", "timeout_seconds": 30}
            assert client.put(f"/models/{profile['id']}", json=slow_profile).status_code == 200
            slow = client.post(
                "/runs", json={"title": "Worker 独立执行验收", "text": "Synthetic input"}
            ).json()
            wait_for(lambda: client.get(f"/runs/{slow['id']}").json()["status"] == "running")
            stop_process(container, "api")
            # Supervisor restarts API; task must still complete.
            wait_for(lambda: client.get("/health").status_code == 200)
            independent = wait_for(
                lambda: (
                    value
                    if (value := client.get(f"/runs/{slow['id']}").json())["status"]
                    in {"succeeded", "failed", "interrupted"}
                    else None
                ),
                90,
            )
            assert independent["status"] == "succeeded", independent.get("error")
            # Interrupt a slow task and restart Worker: the same run must never be replayed.
            interrupted = client.post(
                "/runs", json={"title": "Worker 中断验收", "text": "Synthetic input"}
            ).json()
            wait_for(lambda: client.get(f"/runs/{interrupted['id']}").json()["status"] == "running")
            stop_process(container, "worker")
            stopped = wait_for(
                lambda: (
                    value
                    if (value := client.get(f"/runs/{interrupted['id']}").json())["status"]
                    in {"succeeded", "failed", "interrupted"}
                    else None
                ),
                90,
            )
            assert stopped["status"] == "interrupted", stopped["status"]
            wait_for(lambda: client.get("/system/worker").json()["alive"])
            assert (
                client.put(f"/models/{profile['id']}", json={**profile, "model": "test-model"}).status_code
                == 200
            )
            assert client.put("/system/config", json={"project_name": "CrewAI Base"}).status_code == 200
            write_env(
                ROOT / f".env.smoke-admin-{suffix}",
                {"SMOKE_USERNAME": "smoke_admin", "SMOKE_PASSWORD": password},
            )
            report.append(
                {
                    "prefix": prefix,
                    "image": image,
                    "database": database,
                    "container": container,
                    "api": True,
                    "worker": True,
                    "crewai_flow": True,
                    "sse_replay": True,
                    "persistent_recreate": True,
                    "independent_worker": True,
                    "interrupted_no_replay": True,
                    "authenticated_download": True,
                    "non_root": True,
                    "static_deep_link": True,
                    "usage_recorded": True,
                    "real_provider": False,
                }
            )
            print(f"PASS {prefix}: Docker + MySQL + actual CrewAI Flow + synthetic provider", flush=True)
            client.close()
        (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if args.keep:
            print(
                "Keeping synthetic test environment for browser review; press Ctrl+C to stop provider.",
                flush=True,
            )
            while True:
                time.sleep(1)
    finally:
        server.shutdown()
        if not args.keep:
            for container, volumes in resources:
                docker("rm", "-f", container, check=False)
                for volume in volumes:
                    docker("volume", "rm", volume, check=False)
            for suffix in ["root", "prefix"]:
                database = f"crewai_base_smoke_{suffix}"
                docker(
                    "exec",
                    args.db_container,
                    "sh",
                    "-c",
                    'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -e "$1"',
                    "sh",
                    f"DROP DATABASE IF EXISTS {database}",
                    check=False,
                )


if __name__ == "__main__":
    main()
