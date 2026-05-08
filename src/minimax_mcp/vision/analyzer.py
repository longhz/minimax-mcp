"""
MiniMax MCP — Vision Analyzer

借鉴 OpenHanako vision-bridge.js 核心设计：
- 双模式分析：quick（简洁）/ detailed（结构化 7 维度）
- 缓存优先：先查 LRU + 磁盘，避免重复调 API
- 格式化输出：将 API 返回的结构化文本包装为标准格式

对应 OpenHanako:
  _analyzeImageAsNote() → quick 模式
  _analyzeImageWithPrimitives() → detailed 模式（但 MiniMax 目前无 grounding，故用结构化文本替代坐标输出）
"""

import sys
from typing import Optional

from .prompts import build_quick_prompt, build_detailed_prompt
from .cache import VisionCache
from ..client import MiniMaxClient


# 全局缓存实例
_cache: Optional[VisionCache] = None


def _get_cache() -> VisionCache:
    global _cache
    if _cache is None:
        _cache = VisionCache()
    return _cache


def analyze_image(
    client: MiniMaxClient,
    image_url: str,
    prompt: str = "",
    mode: str = "detailed",
    use_cache: bool = True,
) -> dict:
    """分析图片内容

    借鉴 OpenHanako VisionBridge.prepare() + _analyzeImage() 流程：
    1. 检查缓存
    2. 构建 prompt（quick/detailed）
    3. 调用 MiniMax understand_image API
    4. 缓存结果
    5. 格式化返回

    Args:
        client: MiniMax API 客户端
        image_url: 图片 URL 或本地路径
        prompt: 用户对图片的具体问题（可选）
        mode: "quick" 或 "detailed"
        use_cache: 是否使用缓存

    Returns:
        {
            success: bool,
            mode: str,
            analysis: str,
            cached: bool,
            image_url: str,
        }
    """
    cache = _get_cache()

    # Step 1: 查缓存
    if use_cache:
        cached = cache.get(image_url, prompt, mode)
        if cached:
            print(f"[Vision] Cache hit for {image_url[:60]}", file=sys.stderr)
            return {
                "success": True,
                "mode": mode,
                "analysis": cached,
                "cached": True,
                "image_url": image_url,
            }

    # Step 2: 构建 prompt
    if mode == "detailed":
        api_prompt = build_detailed_prompt(prompt)
    else:
        api_prompt = build_quick_prompt(prompt)

    print(f"[Vision] Analyzing image (mode={mode}): {image_url[:80]}", file=sys.stderr)

    # Step 3: 调用 API
    result = client.understand_image(prompt=api_prompt, image_url=image_url)

    if not result.get("success"):
        return {
            "success": False,
            "mode": mode,
            "analysis": "",
            "error": result.get("error", "Unknown error"),
            "detail": result.get("detail", ""),
            "cached": False,
            "image_url": image_url,
        }

    # Step 4: 提取分析文本
    # 实际 API 响应: {"content": "...", "base_resp": {...}, "success": true}
    raw_analysis = (
        result.get("content")
        or result.get("analysis")
        or result.get("data", {}).get("reply")
        or str(result)
    )

    # Step 5: 缓存结果
    if use_cache and raw_analysis:
        cache.put(image_url, prompt, mode, raw_analysis)

    return {
        "success": True,
        "mode": mode,
        "analysis": raw_analysis,
        "cached": False,
        "image_url": image_url,
    }


def get_cache_stats() -> dict:
    """获取缓存统计"""
    return _get_cache().stats()


def flush_cache():
    """强制刷缓存到磁盘"""
    _get_cache().flush()
