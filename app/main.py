import logging
import time

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from openai import OpenAIError

from .errors import on_upstream_error, on_validation_error
from .routers import chat, search

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    force=True,   # ← 关键：覆盖 uvicorn 的 dictConfig
)

print("模块加载时间:", time.strftime("%H:%M:%S"))

app = FastAPI()

# 全局异常处理：上游错误 + 参数校验错误
app.add_exception_handler(OpenAIError, on_upstream_error)
app.add_exception_handler(RequestValidationError, on_validation_error)

app.include_router(search.router)
app.include_router(chat.router)
