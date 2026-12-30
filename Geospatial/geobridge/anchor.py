"""Site anchor: the link between model space and a projected coordinate system.

CAD and GIS files usually sit in State Plane (or UTM) coordinates, millions of
units from the origin. Rhino and Revit models sit in model space around a
project base point. A `SiteAnchor` records how the two line up, so geometry
can move between them in either direction without losing its location.

Convention
----------
* ``base_e, base_n, base_z``: State Plane coordinates of the model origin
  (the project base point), in ``crs_unit``.
* ``north_bearing_deg``: compass bearing of the model's +Y axis measured
  clockwise from grid north. ``0`` means model north is grid north; ``30``
  means model north points 30 degrees east of grid north.
* ``model_unit`` / ``crs_unit``: linear units (see ``geobridge.units``).
* ``grid_scale``: optional combined scale factor applied to horizontal
  distances (ground -> grid). Leave at ``1.0`` unless a surveyor gives one.

    E = base_e + k*u*( x*cos(b) + y*sin(b))
    N = base_n + k*u*(-x*sin(b) + y*cos(b))
    Z = base_z + u*z

where ``u`` converts model units to CRS units, ``k`` is ``grid_scale`` and
``b`` is ``north_bearing_deg``.
"""

import json
import math
from dataclasses import asdict, dataclass, field
from typing import List, Optional

from . import units

_COMMON_UNIT_RATIOS = {
    0.3048: "feet drawn as metres (or the reverse)",
    3.280839895: "metres drawn as feet (or the reverse)",
    12.0: "inches vs feet",
    1.0 / 12.0: "feet vs inches",
    1000.0: "millimetres vs metres",
    0.001: "metres vs millimetres",
    25.4: "millimetres vs inches",
    304.8: "millimetres vs feet",
    1.0 / 304.8: "feet vs millimetres",
}


@dataclass
class SiteAnchor:
    base_e: float
    base_n: float
    base_z: float = 0.0
    north_bearing_deg: float = 0.0
    model_unit: str = "ft"
    crs_unit: str = "us_ft"
    grid_scale: float = 1.0
    epsg: Optional[int] = None
    name: str = ""

    def __post_init__(self):
        self.model_unit = units.normalize(self.model_unit)
        self.crs_unit = units.normalize(self.crs_unit)
        self.base_e = float(self.base_e)
        self.base_n = float(self.base_n)
        self.base_z = float(self.base_z)
        self.north_bearing_deg = float(self.north_bearing_deg)
        self.grid_scale = float(self.grid_scale)
        if self.grid_scale <= 0:
            raise ValueError("grid_scale must be positive.")
        if self.epsg is not None:
            self.epsg = int(self.epsg)

    # ------------------------------------------------------------- helpers
    @property
    def unit_factor(self):
        """Model units -> CRS units."""
        return units.factor(self.model_unit, self.crs_unit)

    def _cs(self):
        b = math.radians(self.north_bearing_deg)
        return math.cos(b), math.sin(b)

    # ---------------------------------------------------------- transforms
    def to_crs(self, x, y, z=0.0):
        """Model-space point -> CRS (State Plane) point."""
        c, s = self._cs()
        h = self.grid_scale * self.unit_factor
        return (
            self.base_e + h * (x * c + y * s),
            self.base_n + h * (-x * s + y * c),
            self.base_z + self.unit_factor * z,
        )

    def to_model(self, e, n, z=0.0):
        """CRS (State Plane) point -> model-space point."""
        c, s = self._cs()
        h = self.grid_scale * self.unit_factor
        de, dn = (e - self.base_e) / h, (n - self.base_n) / h
        return (
            de * c - dn * s,
            de * s + dn * c,
            (z - self.base_z) / self.unit_factor,
        )

    def to_crs_matrix(self):
        """4x4 row-major affine matrix equivalent to `to_crs`."""
        c, s = self._cs()
        h = self.grid_scale * self.unit_factor
        u = self.unit_factor
        return [
            [h * c, h * s, 0.0, self.base_e],
            [-h * s, h * c, 0.0, self.base_n],
            [0.0, 0.0, u, self.base_z],
            [0.0, 0.0, 0.0, 1.0],
        ]

    def to_model_matrix(self):
        """4x4 row-major affine matrix equivalent to `to_model`."""
        c, s = self._cs()
        h = self.grid_scale * self.unit_factor
        u = self.unit_factor
        # Inverse of [h*R | t]: [R^T/h | -R^T t / h]
        r00, r01, r10, r11 = c / h, -s / h, s / h, c / h
        return [
            [r00, r01, 0.0, -(r00 * self.base_e + r01 * self.base_n)],
            [r10, r11, 0.0, -(r10 * self.base_e + r11 * self.base_n)],
            [0.0, 0.0, 1.0 / u, -self.base_z / u],
            [0.0, 0.0, 0.0, 1.0],
        ]

    # --------------------------------------------------------- persistence
    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    def to_json(self):
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    @classmethod
    def from_json(cls, text):
        return cls.from_dict(json.loads(text))

    # --------------------------------------------------------- calibration
    @classmethod
    def fit(cls, model_points, crs_points, model_unit="ft", crs_unit="us_ft",
            fit_scale=False, epsg=None, name=""):
        """Find the anchor that best maps `model_points` onto `crs_points`.

        Give the same physical points (for example property corners) in both
        systems: model coordinates as drawn in Rhino/Revit, CRS coordinates as
        read from the CAD/survey file. Two points fix the anchor; more points
        let the residuals show how well the two drawings agree.
        """
        model_points = [_xyz(p) for p in model_points]
        crs_points = [_xyz(p) for p in crs_points]
        if len(model_points) != len(crs_points):
            raise ValueError("Give the same number of model and CRS points.")
        if len(model_points) < 2:
            raise ValueError("Calibration needs at least two point pairs.")

        u = units.factor(model_unit, crs_unit)
        mx = [p[0] * u for p in model_points]
        my = [p[1] * u for p in model_points]
        ce = [p[0] for p in crs_points]
        cn = [p[1] for p in crs_points]
        k = len(mx)
        mxc, myc = sum(mx) / k, sum(my) / k
        cec, cnc = sum(ce) / k, sum(cn) / k

        sxx = sxy = norm = 0.0
        for i in range(k):
            ax, ay = mx[i] - mxc, my[i] - myc
            bx, by = ce[i] - cec, cn[i] - cnc
            sxx += ax * bx + ay * by
            sxy += ax * by - ay * bx
            norm += ax * ax + ay * ay
        if norm == 0.0:
            raise ValueError("Model points must not all be at the same location.")

        phi = math.atan2(sxy, sxx)  # counter-clockwise rotation model -> CRS
        free_scale = math.hypot(sxx, sxy) / norm
        scale = free_scale if fit_scale else 1.0

        bearing = -math.degrees(phi)
        bearing = (bearing + 180.0) % 360.0 - 180.0
        c, s = math.cos(-phi), math.sin(-phi)  # cos(b), sin(b)
        base_e = cec - scale * (mxc * c + myc * s)
        base_n = cnc - scale * (-mxc * s + myc * c)
        base_z = sum(cp[2] - u * mp[2] for mp, cp in zip(model_points, crs_points)) / k

        anchor = cls(base_e, base_n, base_z, bearing, model_unit, crs_unit,
                     grid_scale=scale, epsg=epsg, name=name)

        residuals = []
        for mp, cp in zip(model_points, crs_points):
            e, n, _ = anchor.to_crs(*mp)
            residuals.append(math.hypot(e - cp[0], n - cp[1]))
        rms = math.sqrt(sum(r * r for r in residuals) / k)

        warnings = []
        if abs(free_scale - 1.0) > 0.01:
            hint = _unit_hint(free_scale)
            warnings.append(
                "The two point sets differ in size by a factor of {:.6g}. Check the "
                "model and CRS units{}.".format(free_scale, " ({})".format(hint) if hint else "")
            )
        elif fit_scale and abs(free_scale - 1.0) > 0.001:
            warnings.append(
                "Fitted scale factor {:.6f} is unusual for a State Plane grid scale "
                "(normally within 0.1% of 1).".format(free_scale)
            )
        return FitResult(anchor, rms, max(residuals), residuals, warnings, free_scale)


@dataclass
class FitResult:
    anchor: SiteAnchor
    rms: float
    max_residual: float
    residuals: List[float] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    fitted_scale: float = 1.0


def _xyz(p):
    p = tuple(float(v) for v in p)
    if len(p) == 2:
        return (p[0], p[1], 0.0)
    if len(p) == 3:
        return p
    raise ValueError("Points must have 2 or 3 coordinates, got {}.".format(len(p)))


def _unit_hint(scale):
    for ratio, text in _COMMON_UNIT_RATIOS.items():
        if abs(scale / ratio - 1.0) < 0.01:
            return text
    return ""
