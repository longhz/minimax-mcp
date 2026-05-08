"""
MiniMax MCP — Vision Cache

借鉴 OpenHanako vision-bridge.js 的双重缓存设计：
1. 内存 LRU 缓存（快速命中，避免重复 API 调用）
2. 磁盘 JSON 持久化（跨进程/跨会话恢复）

缓存键 = hash(image_url + prompt + mode)
"""

import hashlib
import json
import time
from collections import OrderedDict
from pathlib import Path
from typing import Optional

from .. import config


class VisionCache:
    """视觉分析 LRU 缓存 + 磁盘持久化"""

    def __init__(self):
        self._max_size = config.CACHE_MAX_SIZE
        self._ttl_seconds = config.CACHE_TTL_DAYS * 86400
        self._memory: OrderedDict[str, dict] = OrderedDict()
        self._disk_path = config.CACHE_DIR / "vision_cache.json"
        self._dirty = False

        # 启动时从磁盘恢复
        self._load_from_disk()

    # ── Public API ──────────────────────────────────────────

    def get(self, image_url: str, prompt: str, mode: str) -> Optional[str]:
        """查询缓存，命中则返回分析文本，否则返回 None"""
        key = self._make_key(image_url, prompt, mode)
        entry = self._memory.get(key)
        if entry:
            if time.time() - entry["ts"] > self._ttl_seconds:
                del self._memory[key]
                self._dirty = True
                return None
            # 移到 LRU 末尾（最近使用）
            self._memory.move_to_end(key)
            return entry["analysis"]
        return None

    def put(self, image_url: str, prompt: str, mode: str, analysis: str):
        """写入缓存"""
        key = self._make_key(image_url, prompt, mode)
        self._memory[key] = {
            "ts": time.time(),
            "analysis": analysis,
        }
        self._memory.move_to_end(key)

        # LRU 淘汰
        while len(self._memory) > self._max_size:
            self._memory.popitem(last=False)

        self._dirty = True

        # 每 10 次写入刷一次磁盘
        if len(self._memory) % 10 == 0:
            self._flush()

    def flush(self):
        """强制刷盘"""
        self._flush()

    def stats(self) -> dict:
        """返回缓存统计"""
        return {
            "size": len(self._memory),
            "max_size": self._max_size,
            "disk_path": str(self._disk_path),
            "ttl_days": config.CACHE_TTL_DAYS,
        }

    # ── Internal ────────────────────────────────────────────

    def _make_key(self, image_url: str, prompt: str, mode: str) -> str:
        raw = f"{image_url}|{prompt}|{mode}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def _flush(self):
        if not self._dirty:
            return
        try:
            data = {
                "updated": time.time(),
                "entries": list(self._memory.items()),
            }
            self._disk_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._disk_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self._disk_path)
            self._dirty = False
        except Exception:
            pass  # 磁盘写入失败不影响主流程

    def _load_from_disk(self):
        if not self._disk_path.exists():
            return
        try:
            data = json.loads(self._disk_path.read_text(encoding="utf-8"))
            now = time.time()
            for key, entry in data.get("entries", []):
                if now - entry.get("ts", 0) > self._ttl_seconds:
                    continue
                self._memory[key] = entry
            # 按时间排序
            sorted_entries = sorted(self._memory.items(), key=lambda x: x[1].get("ts", 0))
            self._memory = OrderedDict(sorted_entries)
            # LRU 淘汰
            while len(self._memory) > self._max_size:
                self._memory.popitem(last=False)
        except Exception:
            self._memory = OrderedDict()
