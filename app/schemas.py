from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class ChatIn(BaseModel):
    question: str = Field(min_length=1, max_length=500, description="用户提问", examples=["医保报销比例是多少？"])


# class SearchIn(BaseModel):
#     q: str = Field(min_length=1, max_length=100)
#     limit: int = Field(default=10, ge=1, le=50)
#     tags: list[str] = Field(default_factory=list)

# class SearchIn(BaseModel):
#     q: str = Field(
#         min_length=1, max_length=100,
#         description="检索关键词，1-100 字符",
#         examples=["医保报销"],
#     )
#     limit: int = Field(default=10, ge=1, le=50, description="返回条数")
#     tags: list[str] = Field(default_factory=list, max_length=5, description="标签过滤，最多 5 个")
#     date: datetime = Field(ge=datetime.now())

class SearchIn(BaseModel):
    q: str = Field(
        min_length=1, max_length=100,
        description="检索关键词，1-100 字符",
        examples=["医保报销"],
    )
    limit: int = Field(default=10, ge=1, le=50, description="返回条数")
    tags: list[str] = Field(default_factory=list, max_length=5, description="标签过滤，最多 5 个")
    date: datetime | None = Field(default=None, description="生效时间下限，须晚于当前时间")

    # 这么写是因为日期如果用datetime.now()只会在启动时刷新一下时间，改成这样就是每次校验的当前时间
    @field_validator("date")
    @classmethod
    def date_must_be_future(cls, v: datetime | None) -> datetime | None:
        if v is None:                      # 没传 = 不做此过滤，直接放行
            return v
        if v.tzinfo is None:
            v = v.astimezone()
        if v <= datetime.now(timezone.utc):
            raise ValueError("date 必须晚于当前时间")
        return v
