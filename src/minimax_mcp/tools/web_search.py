"""
MCP Tool: web_search — MiniMax 网络搜索

API: POST {host}/v1/coding_plan/search
Body: {"query": "..."}
"""

from ..client import MiniMaxClient


def web_search(client: MiniMaxClient, query: str) -> dict:
    """使用 MiniMax 进行网络搜索

    Args:
        client: MiniMax API 客户端
        query: 搜索查询词

    Returns:
        {
            success: bool,
            query: str,
            results: [{title, url, snippet, date?}],
            related_searches: [...],
        }
    """
    if not query or not query.strip():
        return {"success": False, "error": "query 不能为空"}

    result = client.web_search(query=query.strip())

    if not result.get("success"):
        return {
            "success": False,
            "query": query,
            "error": result.get("error", "Search failed"),
            "detail": result.get("detail", ""),
        }

    data = result.get("data", result)

    # 实际响应: {"organic": [{title, link, snippet, ...}]}
    search_results = data.get("organic", [])
    if isinstance(search_results, list):
        formatted = []
        for item in search_results:
            if isinstance(item, str):
                formatted.append({"title": item, "url": "", "snippet": ""})
            elif isinstance(item, dict):
                formatted.append({
                    "title": item.get("title", ""),
                    "url": item.get("link", item.get("url", "")),
                    "snippet": item.get("snippet", item.get("summary", "")),
                    "date": item.get("date", item.get("published", "")),
                })
    else:
        formatted = []

    return {
        "success": True,
        "query": query,
        "results": formatted,
        "result_count": len(formatted),
        "related_searches": data.get("related_searches", []),
        "raw": result,
    }
