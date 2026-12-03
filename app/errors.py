import logging

import openai
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import OpenAIError

logger = logging.getLogger("upstream")

# type → 中文文案，这就是你的"错误消息字典"
CN_MSG = {
    "missing": "缺少必填参数",  # 特殊：需要拼字段名
    "string_too_short": "内容不能为空",
    "string_too_long": "内容过长",
    "less_than_equal": "数值超出上限",
    "greater_than_equal": "数值低于下限",
    "int_parsing": "必须是整数",
    "json_invalid": "请求体格式错误",
    "value_error": "取值不符合要求",  # ← 上一轮让你补的，一起加上
}


async def on_upstream_error(request: Request, exc: OpenAIError):
    # isinstance 链：从最具体到最父，顺序不能错（同 try/except 的道理）
    if isinstance(exc, openai.AuthenticationError):
        status, code, msg = 502, "UPSTREAM_AUTH", "服务配置异常，请联系管理员"
    elif isinstance(exc, openai.RateLimitError):
        status, code, msg = 429, "UPSTREAM_RATE_LIMIT", "请求过于频繁，请稍后重试"
    elif isinstance(exc, openai.APITimeoutError):
        status, code, msg = 504, "UPSTREAM_TIMEOUT", "上游响应超时，请缩短问题后重试"
    elif isinstance(exc, openai.APIConnectionError):
        status, code, msg = 502, "UPSTREAM_UNREACHABLE", "暂时无法连接服务，请稍后重试"
    elif isinstance(exc, openai.APIStatusError):
        status, code, msg = 502, "UPSTREAM_ERROR", "上游服务异常"
    else:
        status, code, msg = 502, "UPSTREAM_UNKNOWN", "上游服务未知错误"

    # 原始异常带栈进日志（运维看），响应里只有抽象 code+message（前端看）
    logger.exception("DeepSeek 调用失败: %s", exc)
    return JSONResponse(status_code=status,
                        content={"code": code, "message": msg})


async def on_validation_error(request: Request, exc: RequestValidationError):
    errors = []
    for e in exc.errors():
        loc = e["loc"]
        # 丢掉开头的 "body"/"query" 等位置标识，保留完整路径
        path = [str(x) for x in loc[1:]] or ["请求体"]
        field = ".".join(path)                    # → "items.0.name"
        code = e["type"]
        msg = CN_MSG.get(code, "参数不合法")
        if code == "missing":
            msg = f"{msg}：{field}"
        elif code in ("less_than_equal", "greater_than_equal"):
            ctx = e.get("ctx", {})
            bound = ctx.get("le", ctx.get("ge"))
            if bound is not None:
                msg = f"{msg}：{field} 限值 {bound}"
        errors.append({"field": field, "code": code, "message": msg})   # ← 不去重，全量 append
    return JSONResponse(status_code=422,
                        content={"code": "INVALID_PARAM",
                                 "message": "参数校验失败",
                                 "errors": errors})
