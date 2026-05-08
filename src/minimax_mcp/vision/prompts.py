"""
MiniMax MCP — Vision Bridge 风格的结构化 Prompt 模板

借鉴 OpenHanako vision-bridge.js 的设计：将视觉分析分为 quick（快速）
和 detailed（结构化详细）两种模式，detailed 模式返回多维度 JSON 分析。
"""

# ── Quick Mode Prompt ──────────────────────────────────────
# 简洁的一次性描述，适合快速浏览图片内容

QUICK_PROMPT = """Describe this image concisely. Include:
1. What is this image about (1 sentence)
2. Key visible text or labels (if any)
3. Main objects and their positions
4. Any notable details (colors, numbers, layout)

Keep the response under 300 words."""


# ── Detailed Mode Prompt ───────────────────────────────────
# 借鉴 OpenHanako Vision Bridge 的分析维度：
# image_overview / visible_text / objects_and_layout /
# charts_or_data / user_request_answer / evidence / uncertainty

DETAILED_PROMPT_TEMPLATE = """Analyze this image thoroughly and return a structured response in the following format.

## image_overview
A concise description of what this image shows overall. Include the type of image (screenshot, photo, chart, document, UI, etc.), the context/setting, and the main subject.

## visible_text
List all readable text visible in the image. Include labels, titles, buttons, menu items, error messages, code snippets, document text, etc. Be as complete as possible with exact wording when legible.

## objects_and_layout
Describe the spatial layout: what objects/elements appear where. Note their relative positions (top-left, center, bottom-right, etc.), approximate sizes, and relationships between elements. For UI screenshots, describe the window structure, panels, toolbars, content areas.

## charts_or_data
If the image contains charts, graphs, tables, or structured data, extract and describe the data. Include axis labels, data series, numerical values, trends, and table headers/rows where visible.

## answer_to_request
{request_section}

## evidence
Cite specific visual evidence from the image that supports your analysis. Reference exact positions, colors, text, or patterns that back up your conclusions.

## uncertainty
Note anything that is unclear, ambiguous, partially hidden, cropped, or that you are uncertain about. Be honest about the limits of what you can see.

{user_request}"""


def build_detailed_prompt(user_request: str = "") -> str:
    """构建 detailed 模式 prompt

    如果用户有具体问题，会生成 answer_to_request 段；
    否则用通用描述段替代。

    借鉴 OpenHanako: user_request 字段驱动定向分析
    """
    if user_request.strip():
        request_section = f"Answer the following request using the image:\n{user_request}"
        user_request_line = f"User's request about this image: {user_request}"
    else:
        request_section = "Describe the main purpose or takeaway of this image."
        user_request_line = ""

    return DETAILED_PROMPT_TEMPLATE.format(
        request_section=request_section,
        user_request=user_request_line,
    )


def build_quick_prompt(user_request: str = "") -> str:
    """构建 quick 模式 prompt"""
    if user_request.strip():
        return f"{QUICK_PROMPT}\n\nSpecifically, the user wants to know: {user_request}"
    return QUICK_PROMPT
