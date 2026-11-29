"""Request and response models for the order API."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
    ]
    quantity: Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    quantity: int
