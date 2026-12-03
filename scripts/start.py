"""Start the local API, Worker and Vite together; never terminates unrelated processes."""

import argparse
import os
import signal
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8896)
    parser.add_argument("--web-port", type=int, default=5178)
    args = parser.parse_args()
    for port in (args.api_port, args.web_port):
        with socket.socket() as test:
            try:
                test.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(f"端口 {port} 已占用，请选择其他端口；不会停止已有进程。") from None
    if not (ROOT / ".env").is_file():
        raise SystemExit("请先执行 uv sync 和 uv run python scripts/init_env.py，并配置 MySQL。")
    subprocess.run(["uv", "run", "--frozen", "crewai-base", "db-upgrade"], cwd=ROOT, check=True)
    env = {
        **os.environ,
        "API_PORT": str(args.api_port),
        "API_HOST": "127.0.0.1",
        "VITE_API_PROXY_TARGET": f"http://127.0.0.1:{args.api_port}",
    }
    children = []
    try:
        for command in [
            ["uv", "run", "--frozen", "crewai-base", "api"],
            ["uv", "run", "--frozen", "crewai-base", "worker"],
            ["pnpm", "--dir", "web", "dev", "--port", str(args.web_port), "--strictPort"],
        ]:
            children.append(subprocess.Popen(command, cwd=ROOT, env=env, start_new_session=True))
        print(f"本地工作台：http://localhost:{args.web_port}；Ctrl+C 停止三个进程，保留数据库。", flush=True)
        while all(process.poll() is None for process in children):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in reversed(children):
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
        for process in children:
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


if __name__ == "__main__":
    main()
