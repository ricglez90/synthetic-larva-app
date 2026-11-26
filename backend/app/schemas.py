from __future__ import annotations

from typing import List

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class LarvaPoint(BaseModel):
    xa: float
    ya: float
    xb: float
    yb: float
    xc: float
    yc: float
    o: float


class GenerateResponse(BaseModel):
    count: int
    image_width: int
    image_height: int
    points: List[LarvaPoint]