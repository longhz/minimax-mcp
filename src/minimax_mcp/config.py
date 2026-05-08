"""
MiniMax MCP — 配置管理

从 config.env 文件读取配置，兼容环境变量覆盖。
优先级：环境变量 > config.env > 默认值
"""

import os
from pathlib import Path
from typing import Optional

# 项目根目录（config.env 所在位置）
PROJECT_ROOT = Path(os.environ.get("MINIMAX_MCP_ROOT", Path(__file__).resolve().parent.parent.parent))

def _load_dotenv(path: Path) -> dict[str, str]:
    """简易 .env 加载器，无外部依赖"""
    result: dict[str, str] = {}
    if not path.exists():
        return result
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and value:
                result[key] = value
    return result

# 加载 config.env
_env = _load_dotenv(PROJECT_ROOT / "config.env")

def _get(key: str, default: str = "") -> str:
    """env var > config.env > default"""
    return os.environ.get(key) or _env.get(key) or default


# ── 公开配置 ──────────────────────────────────────────────

# API
API_KEY: str = _get("MINIMAX_API_KEY")
API_HOST: str = _get("MINIMAX_API_HOST", "https://api.minimaxi.com")

# 输出目录
IMAGE_OUTPUT_DIR: Path = Path(_get("MINIMAX_IMAGE_OUTPUT_DIR", str(Path.home() / "Pictures" / "MiniMax"))).expanduser()
IMAGE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 缓存
CACHE_DIR: Path = Path(_get("MINIMAX_CACHE_DIR", str(Path.home() / ".minimax-mcp" / "cache"))).expanduser()
CACHE_DIR.mkdir(parents=True, exist_ok=True)
CACHE_MAX_SIZE: int = int(_get("MINIMAX_CACHE_MAX_SIZE", "256"))
CACHE_TTL_DAYS: int = int(_get("MINIMAX_CACHE_TTL_DAYS", "7"))

# 视觉分析
VISION_DEFAULT_MODE: str = _get("MINIMAX_VISION_DEFAULT_MODE", "detailed")  # "quick" | "detailed"

# 日志
LOG_LEVEL: str = _get("MINIMAX_LOG_LEVEL", "INFO")


def validate() -> list[str]:
    """校验必要配置，返回缺失项列表"""
    missing = []
    if not API_KEY or API_KEY == "your_token_plan_api_key_here":
        missing.append("MINIMAX_API_KEY — 请在 config.env 中设置 Token Plan API Key")
    return missing


def status() -> dict:
    """返回配置摘要（隐藏敏感信息）"""
    return {
        "api_host": API_HOST,
        "api_key_set": bool(API_KEY and API_KEY != "your_token_plan_api_key_here"),
        "image_output_dir": str(IMAGE_OUTPUT_DIR),
        "cache_dir": str(CACHE_DIR),
        "cache_max_size": CACHE_MAX_SIZE,
        "cache_ttl_days": CACHE_TTL_DAYS,
        "vision_default_mode": VISION_DEFAULT_MODE,
        "log_level": LOG_LEVEL,
    }
