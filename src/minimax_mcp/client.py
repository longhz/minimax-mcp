"""
MiniMax MCP — HTTP API Client

统一封装 MiniMax API 的 HTTP 调用，处理认证、重试、错误。
"""

import json
import sys
import time
from typing import Optional

import httpx

from . import config


class MiniMaxClient:
    """MiniMax API HTTP 客户端"""

    def __init__(self):
        self._api_key = config.API_KEY
        self._api_host = config.API_HOST.rstrip("/")
        self._client = httpx.Client(
            timeout=httpx.Timeout(120.0),
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
        )

    def close(self):
        self._client.close()

    # ── Token Plan Remains ────────────────────────────────────

    def get_remains(self) -> dict:
        """查询 Token Plan 剩余额度

        GET {host}/v1/token_plan/remains
        """
        return self._request("GET", "/v1/token_plan/remains")

    # ── Web Search ───────────────────────────────────────────

    def web_search(self, query: str) -> dict:
        """网络搜索

        POST {host}/v1/coding_plan/search
        Body: {"query": "..."}
        """
        return self._request("POST", "/v1/coding_plan/search", body={"q": query})

    # ── Image Understanding ──────────────────────────────────

    def understand_image(self, prompt: str, image_url: str) -> dict:
        """图片理解

        POST {host}/v1/coding_plan/vlm
        Body: {"prompt": "...", "image_url": "data:image/...;base64,..."}

        image_url 支持:
          - HTTP/HTTPS URL
          - data:image/...;base64,... data URL
          - 本地文件路径（由 image_understand 工具预先转为 data URL）
        """
        return self._request(
            "POST",
            "/v1/coding_plan/vlm",
            body={"prompt": prompt, "image_url": image_url},
        )

    # ── Image Generation ─────────────────────────────────────

    def generate_image(
        self,
        prompt: str,
        model: str = "image-01",
        aspect_ratio: str = "1:1",
        n: int = 1,
        prompt_optimizer: bool = True,
        response_format: str = "url",
    ) -> dict:
        """图片生成

        POST {host}/v1/image_generation
        Body: {"model": "image-01", "prompt": "...", ...}
        """
        return self._request(
            "POST",
            "/v1/image_generation",
            body={
                "model": model,
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "n": n,
                "prompt_optimizer": prompt_optimizer,
                "response_format": response_format,
            },
        )

    # ── Internal ─────────────────────────────────────────────

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[dict] = None,
        retries: int = 2,
    ) -> dict:
        """发送 HTTP 请求，带重试逻辑"""
        url = f"{self._api_host}{path}"
        log = lambda msg: print(f"[MiniMax API] {msg}", file=sys.stderr)

        for attempt in range(retries + 1):
            try:
                if method == "GET":
                    resp = self._client.get(url)
                else:
                    resp = self._client.post(url, content=json.dumps(body) if body else None)

                if resp.status_code == 429:
                    wait = min(2 ** attempt * 5, 30)
                    log(f"Rate limited, waiting {wait}s (attempt {attempt + 1}/{retries + 1})")
                    time.sleep(wait)
                    continue

                if not resp.is_success:
                    log(f"HTTP {resp.status_code}: {resp.text[:500]}")
                    return {
                        "success": False,
                        "error": f"HTTP {resp.status_code}",
                        "detail": resp.text[:500],
                    }

                data = resp.json()
                data.setdefault("success", True)
                return data

            except httpx.TimeoutException:
                log(f"Request timeout (attempt {attempt + 1})")
                if attempt < retries:
                    time.sleep(3)
                else:
                    return {"success": False, "error": "Request timeout after retries"}
            except Exception as e:
                log(f"Request failed: {e}")
                return {"success": False, "error": str(e)}

        return {"success": False, "error": "Max retries exceeded"}
