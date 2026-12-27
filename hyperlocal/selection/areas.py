import math
from dataclasses import dataclass, asdict

from shapely.geometry import shape

# ----------------  types ----------------

RURAL_BLOCK = "rural_block"
VALID_TYPES = (RURAL_BLOCK,)


# ---------------- Area ----------------

@dataclass
class Area:
    area_id: str
    name: str
    boundary_geojson: dict
    district: str = None
    area_type: str = RURAL_BLOCK
    centroid_coords: tuple = None
    area_sq_km: float = None

    def __post_init__(self):
        if self.area_type not in VALID_TYPES:
            raise ValueError(f"area_type must be one of {VALID_TYPES}")

        geometry = shape(self.boundary_geojson)
        centre = geometry.centroid
        self.centroid_coords = (round(centre.y, 5), round(centre.x, 5))

        if self.area_sq_km is None:
            km_per_degree = 111.32
            sq_km = geometry.area * km_per_degree ** 2 * math.cos(math.radians(centre.y))
            self.area_sq_km = round(sq_km, 2)

    def to_dict(self):
        return asdict(self)