"""Generate local application secrets without writing them to stdout."""

import argparse
import os
from pathlib import Path
from secrets import token_urlsafe

from cryptography.fernet import Fernet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=".env")
    args = parser.parse_args()
    path = Path(args.output)
    template = Path(__file__).resolve().parents[1] / ".env.example"
    content = template.read_text().replace("REPLACE_WITH_FERNET_KEY", Fernet.generate_key().decode())
    content = content.replace("REPLACE_WITH_BOOTSTRAP_TOKEN", token_urlsafe(32))
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(content)
    print(f"已创建 {path}（权限 600）。请在本机编辑 MySQL 参数；初始化凭证位于该文件。")


if __name__ == "__main__":
    main()
