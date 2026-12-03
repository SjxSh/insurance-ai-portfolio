from fastapi import APIRouter

from ..schemas import SearchIn

router = APIRouter(tags=["search"])


@router.get("/")
def read_root():
    return {"W2": "OK"}


@router.get("/products/{product_id}")
def read_products(product_id: int):
    return {"product_id": product_id}


@router.get("/search")
def search(q: str, limit: int = 10):
    return {"q": q, "limit": limit}


@router.post("/search")
def search_post(data: SearchIn):
    return {"received": data.q, "limit": data.limit, "tags": data.tags, "date": data.date}
