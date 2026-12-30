"""Map projections used by US State Plane and UTM coordinate systems.

Formulas follow IOGP Publication 373-7-2, *Geomatics Guidance Note 7, part 2:
Coordinate Conversions and Transformations including Formulas*:

* Lambert Conic Conformal (2SP), EPSG method 9802.
* Transverse Mercator, EPSG method 9807, using the Krüger series ("JHS
  formula") to fourth order in the third flattening.

All lengths are metres and all angles are degrees at the public interface.
Accuracy is checked against PROJ in tests/test_crs.py (better than 1 mm inside
each zone's area of use).
"""

import math


def _wrap(rad):
    """Wrap an angle in radians to [-pi, pi)."""
    return (rad + math.pi) % (2.0 * math.pi) - math.pi


def _wrap_deg(deg):
    return (deg + 180.0) % 360.0 - 180.0


class Ellipsoid:
    def __init__(self, a, inv_f):
        self.a = float(a)
        self.f = 1.0 / float(inv_f)
        self.e2 = self.f * (2.0 - self.f)
        self.e = math.sqrt(self.e2)


GRS80 = Ellipsoid(6378137.0, 298.257222101)
WGS84 = Ellipsoid(6378137.0, 298.257223563)


class LambertConformalConic2SP:
    def __init__(self, ellipsoid, lat0, lon0, lat1, lat2, fe=0.0, fn=0.0):
        self.ell = ellipsoid
        self.lon0 = math.radians(lon0)
        self.fe, self.fn = float(fe), float(fn)
        e = ellipsoid.e
        p0, p1, p2 = (math.radians(v) for v in (lat0, lat1, lat2))
        m1, m2 = self._m(p1), self._m(p2)
        t0, t1, t2 = self._t(p0), self._t(p1), self._t(p2)
        if abs(p1 - p2) < 1e-12:
            self.n = math.sin(p1)
        else:
            self.n = (math.log(m1) - math.log(m2)) / (math.log(t1) - math.log(t2))
        self.F = m1 / (self.n * t1 ** self.n)
        self.r0 = ellipsoid.a * self.F * t0 ** self.n
        self._e = e

    def _m(self, phi):
        s = math.sin(phi)
        return math.cos(phi) / math.sqrt(1.0 - self.ell.e2 * s * s)

    def _t(self, phi):
        e = self.ell.e
        s = math.sin(phi)
        return math.tan(math.pi / 4.0 - phi / 2.0) / ((1.0 - e * s) / (1.0 + e * s)) ** (e / 2.0)

    def forward(self, lon, lat):
        phi = math.radians(lat)
        lam = math.radians(lon)
        r = self.ell.a * self.F * self._t(phi) ** self.n
        theta = self.n * _wrap(lam - self.lon0)
        return (self.fe + r * math.sin(theta), self.fn + self.r0 - r * math.cos(theta))

    def inverse(self, x, y):
        e = self.ell.e
        dx = x - self.fe
        dy = self.r0 - (y - self.fn)
        sign = 1.0 if self.n > 0 else -1.0
        r = sign * math.hypot(dx, dy)
        theta = math.atan2(sign * dx, sign * dy)
        t = (r / (self.ell.a * self.F)) ** (1.0 / self.n)
        phi = math.pi / 2.0 - 2.0 * math.atan(t)
        for _ in range(15):
            s = math.sin(phi)
            nxt = math.pi / 2.0 - 2.0 * math.atan(t * ((1.0 - e * s) / (1.0 + e * s)) ** (e / 2.0))
            if abs(nxt - phi) < 1e-14:
                phi = nxt
                break
            phi = nxt
        lam = theta / self.n + self.lon0
        return (_wrap_deg(math.degrees(lam)), math.degrees(phi))


class TransverseMercator:
    def __init__(self, ellipsoid, lat0, lon0, k0, fe=0.0, fn=0.0):
        self.ell = ellipsoid
        self.lon0 = math.radians(lon0)
        self.k0 = float(k0)
        self.fe, self.fn = float(fe), float(fn)
        f = ellipsoid.f
        n = f / (2.0 - f)
        n2, n3, n4 = n * n, n ** 3, n ** 4
        self.B = ellipsoid.a / (1.0 + n) * (1.0 + n2 / 4.0 + n4 / 64.0)
        self.h = (
            n / 2.0 - 2.0 / 3.0 * n2 + 5.0 / 16.0 * n3 + 41.0 / 180.0 * n4,
            13.0 / 48.0 * n2 - 3.0 / 5.0 * n3 + 557.0 / 1440.0 * n4,
            61.0 / 240.0 * n3 - 103.0 / 140.0 * n4,
            49561.0 / 161280.0 * n4,
        )
        self.hi = (
            n / 2.0 - 2.0 / 3.0 * n2 + 37.0 / 96.0 * n3 - 1.0 / 360.0 * n4,
            1.0 / 48.0 * n2 + 1.0 / 15.0 * n3 - 437.0 / 1440.0 * n4,
            17.0 / 480.0 * n3 - 37.0 / 840.0 * n4,
            4397.0 / 161280.0 * n4,
        )
        self.M0 = self._meridional_arc(math.radians(lat0))

    def _beta(self, phi):
        e = self.ell.e
        q = math.asinh(math.tan(phi)) - e * math.atanh(e * math.sin(phi))
        return math.atan(math.sinh(q))

    def _meridional_arc(self, phi0):
        if phi0 == 0.0:
            return 0.0
        if abs(abs(phi0) - math.pi / 2.0) < 1e-15:
            xi = math.copysign(math.pi / 2.0, phi0)
        else:
            xi0 = self._beta(phi0)  # asin(sin(beta)) == beta
            xi = xi0 + sum(h * math.sin(2 * (i + 1) * xi0) for i, h in enumerate(self.h))
        return self.B * xi

    def forward(self, lon, lat):
        phi = math.radians(lat)
        beta = self._beta(phi)
        eta0 = math.atanh(math.cos(beta) * math.sin(_wrap(math.radians(lon) - self.lon0)))
        xi0 = math.asin(math.sin(beta) * math.cosh(eta0))
        xi, eta = xi0, eta0
        for i, h in enumerate(self.h):
            j = 2 * (i + 1)
            xi += h * math.sin(j * xi0) * math.cosh(j * eta0)
            eta += h * math.cos(j * xi0) * math.sinh(j * eta0)
        return (self.fe + self.k0 * self.B * eta, self.fn + self.k0 * (self.B * xi - self.M0))

    def inverse(self, x, y):
        e = self.ell.e
        eta_ = (x - self.fe) / (self.B * self.k0)
        xi_ = ((y - self.fn) + self.k0 * self.M0) / (self.B * self.k0)
        xi0, eta0 = xi_, eta_
        for i, h in enumerate(self.hi):
            j = 2 * (i + 1)
            xi0 -= h * math.sin(j * xi_) * math.cosh(j * eta_)
            eta0 -= h * math.cos(j * xi_) * math.sinh(j * eta_)
        beta = math.asin(math.sin(xi0) / math.cosh(eta0))
        q = math.asinh(math.tan(beta))
        qq = q
        for _ in range(15):
            nxt = q + e * math.atanh(e * math.tanh(qq))
            if abs(nxt - qq) < 1e-14:
                qq = nxt
                break
            qq = nxt
        phi = math.atan(math.sinh(qq))
        lam = self.lon0 + math.asin(math.tanh(eta0) / math.cos(beta))
        return (_wrap_deg(math.degrees(lam)), math.degrees(phi))
