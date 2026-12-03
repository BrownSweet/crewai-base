import { afterEach, describe, expect, it, vi } from "vitest";
import { apiUrl, post, request } from "./client";
afterEach(() => vi.restoreAllMocks());
describe("API client", () => {
  it("uses the configured application prefix", () => {
    expect(apiUrl("/runs")).toBe(`${import.meta.env.BASE_URL}api/v1/runs`);
  });
  it("sends mutation header and same-origin cookies", async () => {
    const fetcher = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response('{"ok":true}', { status: 200 }));
    await post("/auth/logout", {});
    const options = fetcher.mock.calls[0]![1]!;
    expect(new Headers(options.headers).get("X-Requested-With")).toBe(
      "crewai-base",
    );
    expect(options.credentials).toBe("same-origin");
  });
  it("preserves server error messages and signals expired sessions", async () => {
    const expired = vi.fn();
    window.addEventListener("auth-expired", expired);
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        '{"error":{"code":"authentication_required","message":"请先登录"}}',
        { status: 401 },
      ),
    );
    await expect(request("/files")).rejects.toThrow("请先登录");
    expect(expired).toHaveBeenCalledOnce();
    window.removeEventListener("auth-expired", expired);
  });
  it("handles non-JSON gateway errors and unavailable networks", async () => {
    const fetcher = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response("Bad gateway", { status: 502 }));
    await expect(request("/runs")).rejects.toThrow("请求失败");
    fetcher.mockRejectedValue(new TypeError("Failed to fetch"));
    await expect(request("/runs")).rejects.toThrow("无法连接服务器");
  });
});
