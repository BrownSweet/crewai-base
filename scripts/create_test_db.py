"""Create a dedicated local MySQL test container; refuses to overwrite any existing resource."""

import os
import subprocess
from pathlib import Path
from secrets import token_urlsafe

ROOT = Path(__file__).resolve().parents[1]
NAME = "crewai-base-test-db"


def main():
    existing = subprocess.check_output(["docker", "ps", "-aq", "--filter", f"name=^{NAME}$"], text=True)
    if existing.strip():
        raise SystemExit("测试 MySQL 容器已存在；不会更改其配置。")
    path = ROOT / ".env.smoke-db"
    password = token_urlsafe(32)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(
            f"MYSQL_ROOT_PASSWORD={password}\nMYSQL_DATABASE=crewai_base\n"
            f"MYSQL_USER=crewai_base\nMYSQL_PASSWORD={password}\n"
        )
    subprocess.run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            NAME,
            "-p",
            "127.0.0.1:33071:3306",
            "--env-file",
            str(path),
            "mysql:8",
        ],
        check=True,
    )
    print("测试 MySQL 已创建，端口 33071；私有凭据位于 .env.smoke-db，不会写入日志。")


if __name__ == "__main__":
    main()
