from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .generator import SyntheticLarvaGenerator
from .schemas import GenerateResponse, HealthResponse, LarvaPoint

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DISTANCES_CSV = BASE_DIR / "data" / "default_distancias.csv"

raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
ALLOWED_ORIGINS = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app = FastAPI(
    title="Synthetic Larva Point Generator API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def _build_generator(
    image_width: int,
    image_height: int,
    margin: float,
    seed: Optional[int],
    distances_file: Optional[UploadFile],
) -> SyntheticLarvaGenerator:
    """Resolve the distances source (uploaded CSV or default) and instantiate the generator."""
    if distances_file is not None and distances_file.filename:
        content = await distances_file.read()
        if not content:
            raise HTTPException(status_code=422, detail="Uploaded CSV file is empty.")
        source = content
    else:
        if not DEFAULT_DISTANCES_CSV.exists():
            raise HTTPException(
                status_code=500,
                detail="Default distancias.csv is missing on the server.",
            )
        source = DEFAULT_DISTANCES_CSV

    try:
        return SyntheticLarvaGenerator(
            distances_source=source,
            image_width=image_width,
            image_height=image_height,
            margin=margin,
            seed=seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_points_json(
    iterations: int = Form(20, ge=1, le=10000),
    image_width: int = Form(4928, ge=100, le=20000),
    image_height: int = Form(3264, ge=100, le=20000),
    margin: float = Form(0.0, ge=0.0),
    seed: Optional[int] = Form(None),
    distances_file: Optional[UploadFile] = File(None),
) -> GenerateResponse:
    generator = await _build_generator(
        image_width=image_width,
        image_height=image_height,
        margin=margin,
        seed=seed,
        distances_file=distances_file,
    )
    dataset = generator.generate_dataset(iterations=iterations)

    points = [
        LarvaPoint(
            xa=float(row[0]),
            ya=float(row[1]),
            xb=float(row[2]),
            yb=float(row[3]),
            xc=float(row[4]),
            yc=float(row[5]),
            o=float(row[6]),
        )
        for row in dataset
    ]

    return GenerateResponse(
        count=len(points),
        image_width=image_width,
        image_height=image_height,
        points=points,
    )


@app.post("/api/generate/csv")
async def generate_points_csv(
    iterations: int = Form(20, ge=1, le=10000),
    image_width: int = Form(4928, ge=100, le=20000),
    image_height: int = Form(3264, ge=100, le=20000),
    margin: float = Form(0.0, ge=0.0),
    seed: Optional[int] = Form(None),
    distances_file: Optional[UploadFile] = File(None),
) -> StreamingResponse:
    generator = await _build_generator(
        image_width=image_width,
        image_height=image_height,
        margin=margin,
        seed=seed,
        distances_file=distances_file,
    )
    dataset = generator.generate_dataset(iterations=iterations)
    csv_text = generator.to_csv_string(dataset)

    return StreamingResponse(
        io.StringIO(csv_text),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="synthetic_{iterations}.csv"'
        },
    )