#!/usr/bin/env python3
"""
MiniMax MCP Server — 统一 MCP 服务

四合一工具集：
  1. query_quota        — Token Plan 剩余额度查询
  2. web_search         — MiniMax 网络搜索
  3. understand_image   — 图片理解（借鉴 OpenHanako Vision Bridge）
  4. generate_image     — 图片生成（image-01 模型）

Usage:
  python -m minimax_mcp.server
  uv run minimax-mcp
  uvx --from minimax-mcp minimax-mcp
"""

import sys
import json
from pathlib import Path

# 确保项目根在 sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from mcp.server import FastMCP

from minimax_mcp.config import validate, status as config_status
from minimax_mcp.client import MiniMaxClient

# ── FastMCP 实例 ──────────────────────────────────────────
mcp = FastMCP("minimax-mcp")

# 全局客户端（惰性初始化）
_client: MiniMaxClient | None = None


def get_client() -> MiniMaxClient:
    global _client
    if _client is None:
        _client = MiniMaxClient()
    return _client


# ═══════════════════════════════════════════════════════════
# Tool 1: 额度查询
# ═══════════════════════════════════════════════════════════

@mcp.tool()
def query_quota() -> dict:
    """查询 MiniMax Token Plan 剩余额度

    返回文本模型（5小时周期）和其他模型（日周期）的配额使用情况，
    包括已用次数、剩余次数、使用百分比、重置时间等。

    无需参数，使用 config.env 中配置的 API Key。
    """
    from minimax_mcp.tools.quota import query_quota as _run
    return _run(get_client())


# ═══════════════════════════════════════════════════════════
# Tool 2: 网页搜索
# ═══════════════════════════════════════════════════════════

@mcp.tool()
def web_search(query: str) -> dict:
    """使用 MiniMax 进行网络搜索

    Args:
        query: 搜索查询词，例如 "OpenAI GPT-5 发布日期"
    """
    from minimax_mcp.tools.web_search import web_search as _run
    return _run(get_client(), query)


# ═══════════════════════════════════════════════════════════
# Tool 3: 图片理解（借鉴 OpenHanako Vision Bridge）
# ═══════════════════════════════════════════════════════════

@mcp.tool()
def understand_image(
    image_url: str,
    prompt: str = "",
    mode: str = "detailed",
    use_cache: bool = True,
) -> dict:
    """分析图片内容 — 借鉴 OpenHanako Vision Bridge 设计

    两种模式：
    - quick:    简洁描述（~300词），适合快速了解图片内容
    - detailed: 结构化 7 维度分析（image_overview / visible_text /
                objects_and_layout / charts_or_data / answer_to_request /
                evidence / uncertainty），参考 OpenHanako vision-bridge.js

    支持缓存：同一图片+相同prompt不重复调用API（LRU + 磁盘持久化）

    Args:
        image_url: 图片 URL（HTTP/HTTPS）或本地文件路径，支持 JPEG/PNG/GIF/WebP (≤20MB)
        prompt:    对图片的具体问题，如 "这张图片里有什么错误提示？"
        mode:      "quick" 或 "detailed"，默认 detailed
        use_cache: 是否使用缓存，默认 true
    """
    from minimax_mcp.tools.image_understand import understand_image as _run
    return _run(get_client(), image_url, prompt, mode, use_cache)


# ═══════════════════════════════════════════════════════════
# Tool 4: 图片生成
# ═══════════════════════════════════════════════════════════

@mcp.tool()
def generate_image(
    prompt: str,
    model: str = "image-01",
    aspect_ratio: str = "1:1",
    response_format: str = "base64",
    n: int = 1,
    prompt_optimizer: bool = True,
    save_to_disk: bool = True,
) -> dict:
    """使用 MiniMax image-01 生成图片，默认保存到本地

    图片自动保存到配置的输出目录（默认 ~/Pictures/MiniMax）。

    Args:
        prompt:           图片描述文本（英文效果最佳，中文也可）
        model:            模型名称，默认 image-01
        aspect_ratio:     图片比例：1:1 / 16:9 / 9:16 / 3:4 / 4:3，默认 1:1
        response_format:  默认 base64（自动存本地），改 url 则仅返回24h临时链接
        n:                生成数量 1-3，默认 1
        prompt_optimizer: 是否启用提示词优化，默认 true
        save_to_disk:     是否保存到本地（仅 base64 模式有效），默认 true
    """
    from minimax_mcp.tools.image_generate import generate_image as _run
    return _run(
        get_client(),
        prompt,
        model=model,
        aspect_ratio=aspect_ratio,
        response_format=response_format,
        n=n,
        prompt_optimizer=prompt_optimizer,
        save_to_disk=save_to_disk,
    )


# ═══════════════════════════════════════════════════════════
# Tool 5: 清除视觉分析缓存
# ═══════════════════════════════════════════════════════════

@mcp.tool()
def clear_vision_cache() -> dict:
    """清除图片理解缓存（手动触发）

    将内存中的缓存数据强制写入磁盘，并返回当前缓存统计。
    """
    from minimax_mcp.tools.image_understand import clear_vision_cache as _run
    return _run()


# ═══════════════════════════════════════════════════════════
# Resources
# ═══════════════════════════════════════════════════════════

@mcp.resource("minimax://status")
def status() -> str:
    """服务状态"""
    cfg = config_status()
    return json.dumps({
        "service": "minimax-mcp",
        "version": "1.0.0",
        "tools": ["query_quota", "web_search", "understand_image", "generate_image", "clear_vision_cache"],
        "config": cfg,
    }, indent=2, ensure_ascii=False)


@mcp.resource("minimax://config")
def show_config() -> str:
    """当前配置（敏感信息已脱敏）"""
    cfg = config_status()
    return json.dumps(cfg, indent=2, ensure_ascii=False)


# ═══════════════════════════════════════════════════════════
# Entry Point
# ═══════════════════════════════════════════════════════════

def main():
    """启动 MCP 服务"""
    # 配置校验
    missing = validate()
    if missing:
        print("[minimax-mcp] ⚠ 配置不完整:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        print("[minimax-mcp] 请编辑 config.env 填入必要配置后重试", file=sys.stderr)
    else:
        cfg = config_status()
        print(f"[minimax-mcp] ✓ API Host: {cfg['api_host']}", file=sys.stderr)
        print(f"[minimax-mcp] ✓ Image output: {cfg['image_output_dir']}", file=sys.stderr)
        print(f"[minimax-mcp] ✓ Cache dir: {cfg['cache_dir']}", file=sys.stderr)
        print(f"[minimax-mcp] ✓ Vision mode: {cfg['vision_default_mode']}", file=sys.stderr)

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
