import asyncio
import logging
import json

import openai
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

from ..config import settings
from ..schemas import ChatIn

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])

client = AsyncOpenAI(
    api_key=settings.deepseek_api_key,
    base_url=settings.deepseek_base_url,
)


# 非流式，需要等大模型完成完整回答后返回
@router.post("/chat")
async def chat(body: ChatIn):
    resp = await client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "user", "content": body.question}],
    )
    u = resp.usage
    logger.info("usage: prompt=%s completion=%s total=%s",
                u.prompt_tokens, u.completion_tokens, u.total_tokens)
    return {"answer": resp.choices[0].message.content}


# 流式，逐字返回，不等完整回答
@router.post("/chat/stream")
async def chat_stream(request: Request, body: ChatIn):
    async def generate():
        stream = None
        try:
            stream = await client.chat.completions.create(
                model=settings.model,
                messages=[{"role": "user", "content": body.question}],
                stream=True,
                stream_options={"include_usage": True},   # ← 流式加usage
                timeout=settings.request_timeout,
            )
            usage = None  # ← 用来存最后一个 chunk 的 usage
            chunk = None

            async for chunk in stream:
                if await request.is_disconnected():  # 主动探测：客户端已走
                    logger.warning("[DISCONNECT] 主动探测到客户端已走，break")
                    break
                if chunk.choices and chunk.choices[0].delta.content:
                    yield f"data: {json.dumps({'content': chunk.choices[0].delta.content}, ensure_ascii=False)}\n\n"
                # 处理 usage（最后一个 chunk 才有）
                if chunk is not None and chunk.usage:
                    usage = chunk.usage
            # 流结束后，把 usage 也发给前端（可选，或者只打日志）
            if usage:
                usage_data = {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens,
                }
                yield f"data: {json.dumps({'usage': usage_data}, ensure_ascii=False)}\n\n"
                # 同时打日志，方便你调试
                print(
                    f"[USAGE] 输入:{usage.prompt_tokens} 输出:{usage.completion_tokens} 总计:{usage.total_tokens}")
            yield "data: [DONE]\n\n"
        except asyncio.CancelledError:  # 客户端断开，任务被取消
            logger.warning("[DISCONNECT] 任务被取消（ASGI 收到 http.disconnect）")
            raise  # 连接已断，不再 yield
        except openai.APITimeoutError:
            yield f"data: {json.dumps({'error': 'TIMEOUT'}, ensure_ascii=False)}\n\n"
        except openai.APIConnectionError:
            yield f"data: {json.dumps({'error': 'UNREACHABLE'}, ensure_ascii=False)}\n\n"
        except openai.OpenAIError as e:
            yield f"data: {json.dumps({'error': 'UPSTREAM_ERROR'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("流式生成异常: %s", e)
            yield f"data: {json.dumps({'error': 'INTERNAL_ERROR'}, ensure_ascii=False)}\n\n"
        finally:
            logger.info("[CLEANUP] 关上游流，断连/结束统一兜底")
            if stream is not None:
                await stream.close()  # 命门：无论正常/报错/取消都关

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # 防 Nginx 攒满缓冲区才发（症状：憋半天一次性全出来）
            "Connection": "keep-alive",
        },
    )
