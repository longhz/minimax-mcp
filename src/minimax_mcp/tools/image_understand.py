"""
MCP Tool: understand_image — MiniMax 图片理解

借鉴 OpenHanako Vision Bridge 的设计：
- 双模式：quick（快速描述）/ detailed（结构化 7 维度分析）
- 缓存：LRU 内存 + 磁盘 JSON 持久化
- 标准化输出格式
- 本地文件自动转 base64 data URL

对应 OpenHanako:
  VisionBridge.prepare()  → understand_image()
  _analyzeImageAsNote()   → mode="quick"
  _analyzeImageWithPrimitives() → mode="detailed"（文本版，无坐标）
"""

import base64
import sys
from pathlib import Path

from ..client import MiniMaxClient
from ..vision.analyzer import analyze_image, get_cache_stats, flush_cache
from ..config import VISION_DEFAULT_MODE


def _normalize_image_url(raw: str) -> str:
    """将本地文件路径转为 base64 data URL，HTTP/HTTPS URL 原样返回"""
    if raw.startswith("http://") or raw.startswith("https://") or raw.startswith("data:"):
        return raw
    path = Path(raw).expanduser()
    if path.is_file():
        ext = path.suffix.lower()
        mime_map = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".gif": "gif", ".webp": "webp"}
        mime = mime_map.get(ext, "jpeg")
        b64 = base64.b64encode(path.read_bytes()).decode()
        return f"data:image/{mime};base64,{b64}"
    return raw


def understand_image(
    client: MiniMaxClient,
    image_url: str,
    prompt: str = "",
    mode: str = "",
    use_cache: bool = True,
) -> dict:
    """分析图片内容，支持本地文件路径

    借鉴 OpenHanako 的设计，提供两种分析模式：
    - quick:  简洁描述（~300 词），对应 _analyzeImageAsNote()
    - detailed: 结构化 7 维度分析，对应 _analyzeImageWithPrimitives()

    Args:
        client: MiniMax API 客户端
        image_url: 图片 URL（HTTP/HTTPS）或本地文件路径（自动转 base64）
        prompt: 用户对图片的具体问题（可选），如 "这张截图有什么错误？"
        mode: "quick" 或 "detailed"，默认 detailed
        use_cache: 是否使用缓存，默认 true

    Returns:
        {
            success: bool,
            mode: str,
            analysis: str,
            cached: bool,
            image_url: str,
            cache_stats: {...},
        }
    """
    if not image_url:
        return {"success": False, "error": "image_url 不能为空"}

    if mode not in ("quick", "detailed"):
        mode = VISION_DEFAULT_MODE

    # 本地文件自动转 base64 data URL
    normalized_url = _normalize_image_url(image_url)
    print(f"[Vision] Source: {image_url[:80]}", file=sys.stderr)

    result = analyze_image(
        client=client,
        image_url=normalized_url,
        prompt=prompt.strip(),
        mode=mode,
        use_cache=use_cache,
    )

    result["cache_stats"] = get_cache_stats()
    return result


def clear_vision_cache() -> dict:
    """清除视觉分析缓存（手动触发）"""
    flush_cache()
    return {"success": True, "message": "Vision cache flushed to disk", "stats": get_cache_stats()}
