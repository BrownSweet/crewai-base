"""Synthetic OpenAI-compatible server for local integration tests; never contacts a provider."""

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RESULT = {
    "title": "文档整理示例",
    "summary": "这是一个可复用的 AI Web 应用底座，具有独立运行、文档管理与模型观测能力。",
    "key_points": [
        "前后端通过同源 API 连接",
        "任务由独立 Worker 执行",
        "运行与文件通过 MySQL 和数据卷持久保存",
    ],
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if body.get("model") == "slow-test-model":
            time.sleep(8)
        if body.get("model") == "error-test-model":
            self.send_response(503)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"error":{"message":"Synthetic test failure"}}')
            return
        answer = json.dumps(RESULT, ensure_ascii=False) if body.get("response_format") else "OK"
        payload = {
            "id": "synthetic-completion",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": body.get("model", "test-model"),
            "choices": [
                {"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}
            ],
            "usage": {"prompt_tokens": 120, "completion_tokens": 60, "total_tokens": 180},
        }
        content = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        try:
            self.wfile.write(content)
        except BrokenPipeError:
            pass


def start_server(port=0):
    from threading import Thread

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    server = start_server(39090)
    print("Synthetic provider: port 39090", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.shutdown()
