from __future__ import annotations

import io
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np


class SyntheticLarvaGenerator:
    """
    Generates synthetic 2D anatomical landmark coordinates (left eye, right eye,
    and digestive tract) for larvae based on empirical distance measurements.
    """

    def __init__(
        self,
        distances_source: Union[str, Path, bytes, io.StringIO],
        image_width: int = 4928,
        image_height: int = 3264,
        margin: float = 0.0,
        seed: Optional[int] = None,
    ) -> None:
        if margin < 0:
            raise ValueError("margin must be >= 0.")
        if 2 * margin >= image_width or 2 * margin >= image_height:
            raise ValueError(
                f"margin ({margin}) is too large for image dimensions "
                f"({image_width}x{image_height})."
            )

        self.image_width = image_width
        self.image_height = image_height
        self.margin = margin
        self.rng = np.random.default_rng(seed)
        self.sizes = self._load_distances(distances_source)

    @staticmethod
    def _load_distances(
        source: Union[str, Path, bytes, io.StringIO],
    ) -> np.ndarray:
        """Load and validate the (M, 3+) distance matrix from a path or in-memory buffer."""
        try:
            if isinstance(source, bytes):
                buffer = io.StringIO(source.decode("utf-8"))
                data = np.loadtxt(buffer, delimiter=",", ndmin=2)
            elif isinstance(source, io.StringIO):
                data = np.loadtxt(source, delimiter=",", ndmin=2)
            else:
                data = np.loadtxt(Path(source), delimiter=",", ndmin=2)
        except Exception as exc:
            raise ValueError(f"Failed to parse distances CSV: {exc}") from exc

        if data.size == 0 or data.shape[1] < 3:
            raise ValueError(
                "Distances CSV must contain at least 1 row and 3 numeric columns (ab, ac, bc)."
            )

        # Validate triangle inequality (bc >= ab / 2) across all rows
        ab = data[:, 0]
        bc = data[:, 2]
        if np.any(bc < ab / 2.0):
            raise ValueError(
                "Invalid geometry in distances CSV: every row must satisfy bc >= ab / 2."
            )

        return data

    def generate_profile(self) -> Tuple[int, float, float, float]:
        """Sample a random size index, orientation angle (deg), yc, and xc."""
        num_sizes = self.sizes.shape[0]
        size_idx = int(self.rng.integers(0, num_sizes))
        angle_deg = float(self.rng.integers(1, 361))
        yc = float(self.rng.uniform(self.margin, self.image_height - self.margin))
        xc = float(self.rng.uniform(self.margin, self.image_width - self.margin))
        return size_idx, angle_deg, yc, xc

    @staticmethod
    def compute_eye_coordinates(
        xc: float,
        yc: float,
        angle_deg: float,
        ab: float,
        bc: float,
    ) -> Tuple[float, float, float, float]:
        """Compute left eye (xa, ya) and right eye (xb, yb) from (xc, yc) and angle."""
        half_ab = ab / 2.0
        radicand = bc**2 - half_ab**2
        if radicand < 0:
            raise ValueError(
                f"Invalid triangle geometry: bc ({bc}) must be >= ab/2 ({half_ab})."
            )

        h = float(np.sqrt(radicand))
        theta = np.deg2rad(angle_deg)
        cos_t = float(np.cos(theta))
        sin_t = float(np.sin(theta))

        xab = xc + h * cos_t
        yab = yc + h * sin_t

        dx = half_ab * sin_t
        dy = half_ab * cos_t

        xa = xab - dx
        ya = yab + dy
        xb = xab + dx
        yb = yab - dy

        return xa, ya, xb, yb

    def calculate_point(self) -> Tuple[float, float, float, float, float, float, float]:
        """Generate a single synthetic larva sample: (xa, ya, xb, yb, xc, yc, o)."""
        size_idx, angle_deg, yc, xc = self.generate_profile()
        ab = float(self.sizes[size_idx, 0])
        bc = float(self.sizes[size_idx, 2])
        xa, ya, xb, yb = self.compute_eye_coordinates(xc, yc, angle_deg, ab, bc)
        return xa, ya, xb, yb, xc, yc, angle_deg

    def generate_dataset(self, iterations: int = 20) -> np.ndarray:
        """Generate an (iterations, 7) array with columns [xa, ya, xb, yb, xc, yc, o]."""
        points = np.zeros((iterations, 7), dtype=np.float64)
        for i in range(iterations):
            points[i] = self.calculate_point()
        return points

    @staticmethod
    def to_csv_string(points: np.ndarray) -> str:
        """Serialize a generated (N, 7) array to a headerless CSV string."""
        buffer = io.StringIO()
        np.savetxt(buffer, points, delimiter=",", fmt="%.6f")
        return buffer.getvalue()