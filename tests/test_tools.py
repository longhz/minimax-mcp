"""
MiniMax MCP — 基础测试

运行: python -m pytest tests/ -v
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))


class TestConfig:
    def test_config_loads(self):
        from minimax_mcp.config import API_HOST, CACHE_MAX_SIZE
        assert "minimaxi" in API_HOST or "minimax" in API_HOST
        assert CACHE_MAX_SIZE >= 1

    def test_config_status(self):
        from minimax_mcp.config import status
        s = status()
        assert "api_host" in s
        assert "cache_max_size" in s


class TestPrompts:
    def test_quick_prompt(self):
        from minimax_mcp.vision.prompts import build_quick_prompt
        p = build_quick_prompt("")
        assert "Describe" in p

    def test_quick_prompt_with_request(self):
        from minimax_mcp.vision.prompts import build_quick_prompt
        p = build_quick_prompt("这个按钮在哪里？")
        assert "这个按钮在哪里？" in p

    def test_detailed_prompt(self):
        from minimax_mcp.vision.prompts import build_detailed_prompt
        p = build_detailed_prompt("")
        assert "image_overview" in p
        assert "visible_text" in p
        assert "objects_and_layout" in p
        assert "charts_or_data" in p
        assert "uncertainty" in p

    def test_detailed_prompt_with_request(self):
        from minimax_mcp.vision.prompts import build_detailed_prompt
        p = build_detailed_prompt("分析这个错误弹窗")
        assert "分析这个错误弹窗" in p


class TestCache:
    def test_put_and_get(self):
        from minimax_mcp.vision.cache import VisionCache
        cache = VisionCache()
        cache.put("url1", "prompt1", "detailed", "analysis result")
        result = cache.get("url1", "prompt1", "detailed")
        assert result == "analysis result"

    def test_miss(self):
        from minimax_mcp.vision.cache import VisionCache
        cache = VisionCache()
        result = cache.get("nonexistent", "p", "detailed")
        assert result is None

    def test_stats(self):
        from minimax_mcp.vision.cache import VisionCache
        cache = VisionCache()
        stats = cache.stats()
        assert "size" in stats
        assert "max_size" in stats
