from pydantic import BaseModel, field_validator
from typing import Optional, List
from decimal import Decimal


class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: Decimal
    stock_qty: int
    category_id: int
    tags: List[str] = []

    @field_validator("price")
    def price_positive(cls, v):
        if v <= 0:
            raise ValueError("Price must be greater than 0")
        return v

    @field_validator("stock_qty")
    def stock_non_negative(cls, v):
        if v < 0:
            raise ValueError("Stock cannot be negative")
        return v


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = None
    stock_qty: Optional[int] = None
    tags: Optional[List[str]] = None
    is_published: Optional[bool] = None


class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: Decimal
    stock_qty: int
    category_id: int
    seller_id: int
    tags: List[str]
    is_published: bool


class ProductSearch(BaseModel):
    query: Optional[str] = None
    category_id: Optional[int] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    in_stock: bool = True
    page: int = 1
    page_size: int = 20
