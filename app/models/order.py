from pydantic import BaseModel
from typing import Optional, List
from decimal import Decimal
from datetime import datetime
from enum import Enum


class OrderStatus(str, Enum):
    pending = "pending"
    confirmed = "confirmed"
    shipped = "shipped"
    delivered = "delivered"
    cancelled = "cancelled"
    returned = "returned"


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int
    unit_price: Decimal


class AddressSchema(BaseModel):
    street: Optional[str] = None
    city: str
    state: Optional[str] = None
    pin: str
    country: str = "India"


class OrderCreate(BaseModel):
    items: List[OrderItemCreate]
    address: AddressSchema
    coupon_code: Optional[str] = None


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderResponse(BaseModel):
    id: int
    user_id: int
    status: OrderStatus
    total_amount: Decimal
    created_at: datetime
    items: Optional[List[OrderItemResponse]] = None
