"""Shared metrics, Path builder, and high-contrast wedge-serif primitives."""
from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Metrics (UPM 1000) — tuned to 1928 D. Stempel "Fette Metropolis" specimen
# ---------------------------------------------------------------------------
UPM = 1000
CAP = 720
XH = 505
ASC = 745
DESC = -200
OVS = 14          # optical overshoot for round tops/bottoms

SW_CAP = 245      # extra-bold capital vertical stem ("Fette")
SW_LC = 210       # extra-bold lowercase vertical stem
THIN_CAP = 64     # capital horizontal crossbar / hairline
THIN_LC = 58      # lowercase horizontal crossbar / hairline
CURVE_CAP = 72    # top/bottom thickness of round capitals
CURVE_LC = 62     # top/bottom thickness of round lowercase

FL_CAP = 64       # capital wedge serif horizontal flare
SH_CAP = 58       # capital wedge serif bracket height
FL_LC = 52        # lowercase wedge serif horizontal flare
SH_LC = 46        # lowercase wedge serif bracket height
TIP = 14          # crisp serif tip height/thickness

K = 0.5522847498


# ---------------------------------------------------------------------------
# Path builder
# ---------------------------------------------------------------------------
class Path:
    def __init__(self):
        self.segments = []

    def move(self, x, y):
        self.segments.append(("M", (float(x), float(y))))
        return self

    def line(self, x, y):
        self.segments.append(("L", (float(x), float(y))))
        return self

    def curve(self, c1x, c1y, c2x, c2y, x, y):
        self.segments.append(
            ("C", (float(c1x), float(c1y)), (float(c2x), float(c2y)), (float(x), float(y)))
        )
        return self

    def close(self):
        if not self.segments or self.segments[-1][0] != "Z":
            self.segments.append(("Z",))
        return self

    def extend_segments(self, other):
        for seg in other.segments[1:]:
            if seg[0] != "Z":
                self.segments.append(seg)
        return self

    def control_polygon(self):
        pts = []
        for seg in self.segments:
            if seg[0] != "Z":
                pts.extend(seg[1:])
        return pts

    def signed_area(self):
        pts = self.control_polygon()
        if len(pts) < 3:
            return 0.0
        area = 0.0
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            area += x0 * y1 - x1 * y0
        return area / 2.0

    def transformed(self, a, b, c, d, e, f):
        out = Path()

        def t(p):
            x, y = p
            return (a * x + c * y + e, b * x + d * y + f)

        for seg in self.segments:
            if seg[0] == "Z":
                out.segments.append(("Z",))
            else:
                out.segments.append((seg[0], *[t(p) for p in seg[1:]]))
        return out

    def reversed(self):
        pts = []
        start = None
        for seg in self.segments:
            if seg[0] == "M":
                start = seg[1]
            elif seg[0] != "Z":
                pts.append(seg)
        out = Path()
        if start is None or not pts:
            return out
        out.move(*pts[-1][-1])
        for idx in range(len(pts) - 1, -1, -1):
            seg = pts[idx]
            seg_start = start if idx == 0 else pts[idx - 1][-1]
            if seg[0] == "L":
                out.line(*seg_start)
            elif seg[0] == "C":
                c1, c2 = seg[1], seg[2]
                out.curve(c2[0], c2[1], c1[0], c1[1], seg_start[0], seg_start[1])
        out.close()
        return out

    def draw(self, pen):
        if not self.segments:
            return
        pen.moveTo(self.segments[0][1])
        for seg in self.segments[1:]:
            if seg[0] == "L":
                pen.lineTo(seg[1])
            elif seg[0] == "C":
                pen.curveTo(*seg[1:])
            elif seg[0] == "Z":
                pen.closePath()
        if self.segments[-1][0] != "Z":
            pen.closePath()

    def as_fill(self):
        """Clockwise (matching ufo2ft/pathops pipeline)."""
        return self if self.signed_area() < 0 else self.reversed()

    def as_hole(self):
        """Counter-clockwise."""
        return self if self.signed_area() > 0 else self.reversed()


def paths(*ps):
    out = []
    for p in ps:
        if isinstance(p, (list, tuple)):
            out.extend(p)
        elif p is not None:
            out.append(p)
    return [q.as_fill() if q.signed_area() != 0 else q for q in out]


def holes(*ps):
    out = []
    for p in ps:
        if isinstance(p, (list, tuple)):
            out.extend(p)
        elif p is not None:
            out.append(p)
    return [q.as_hole() for q in out]


# ---------------------------------------------------------------------------
# Basic geometric primitives
# ---------------------------------------------------------------------------
def rect(x0, y0, x1, y1):
    return Path().move(x0, y0).line(x1, y0).line(x1, y1).line(x0, y1).close()


def poly(*pts):
    p = Path().move(*pts[0])
    for pt in pts[1:]:
        p.line(*pt)
    return p.close()


def oval(cx, cy, rx, ry):
    kx, ky = K * rx, K * ry
    return (
        Path()
        .move(cx - rx, cy)
        .curve(cx - rx, cy + ky, cx - kx, cy + ry, cx, cy + ry)
        .curve(cx + kx, cy + ry, cx + rx, cy + ky, cx + rx, cy)
        .curve(cx + rx, cy - ky, cx + kx, cy - ry, cx, cy - ry)
        .curve(cx - kx, cy - ry, cx - rx, cy - ky, cx - rx, cy)
        .close()
    )


def circle(cx, cy, r):
    return oval(cx, cy, r, r)


def _arc_points(cx, cy, rx, ry, a0, a1):
    total = math.radians(a1 - a0)
    n = max(1, int(math.ceil(abs(a1 - a0) / 90.0)))
    step = total / n
    segs = []
    for i in range(n):
        t0 = math.radians(a0) + i * step
        t1 = t0 + step
        alpha = 4.0 / 3.0 * math.tan(step / 4.0)
        p0 = (cx + rx * math.cos(t0), cy + ry * math.sin(t0))
        p1 = (cx + rx * math.cos(t1), cy + ry * math.sin(t1))
        d0 = (-rx * math.sin(t0), ry * math.cos(t0))
        d1 = (-rx * math.sin(t1), ry * math.cos(t1))
        c1 = (p0[0] + alpha * d0[0], p0[1] + alpha * d0[1])
        c2 = (p1[0] - alpha * d1[0], p1[1] - alpha * d1[1])
        segs.append((c1, c2, p1))
    return segs


def arc_path(cx, cy, rx, ry, a0, a1, move_to=True):
    p = Path()
    start = (cx + rx * math.cos(math.radians(a0)), cy + ry * math.sin(math.radians(a0)))
    if move_to:
        p.move(*start)
    for c1, c2, p1 in _arc_points(cx, cy, rx, ry, a0, a1):
        p.curve(c1[0], c1[1], c2[0], c2[1], p1[0], p1[1])
    return p


def arcband(cx, cy, rxo, ryo, rxi, ryi, a0, a1):
    """Single-contour annular band between two ellipses from a0 to a1 (deg)."""
    p = arc_path(cx, cy, rxo, ryo, a0, a1)
    inner_end = (
        cx + rxi * math.cos(math.radians(a1)),
        cy + ryi * math.sin(math.radians(a1)),
    )
    p.line(*inner_end)
    p.extend_segments(arc_path(cx, cy, rxi, ryi, a1, a0))
    p.close()
    return p


def quad_from_line(p0, p1, w0, w1=None):
    if w1 is None:
        w1 = w0
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    a = (p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2)
    b = (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2)
    c = (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2)
    d = (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)
    return poly(a, b, c, d)


def diag_band(x0_top, x1_top, y_top, x0_bot, x1_bot, y_bot):
    """Diagonal stroke with horizontal top/bottom cuts (clean cap/baseline fit)."""
    return poly((x0_top, y_top), (x1_top, y_top), (x1_bot, y_bot), (x0_bot, y_bot))


# ---------------------------------------------------------------------------
# Fette Metropolis signature primitives: concave wedge serifs & flared beaks
# ---------------------------------------------------------------------------
def wedge_vstem(
    x, y0, y1, sw=SW_CAP,
    tl=True, tr=True, bl=True, br=True,
    fl=FL_CAP, sh=SH_CAP, tip=TIP,
    fl_tl=None, fl_tr=None, fl_bl=None, fl_br=None,
):
    """Vertical stem with crisp concave-bracketed triangular wedge serifs."""
    ftl = fl if fl_tl is None else fl_tl
    ftr = fl if fl_tr is None else fl_tr
    fbl = fl if fl_bl is None else fl_bl
    fbr = fl if fl_br is None else fl_br

    p = Path()
    # Top edge (left to right)
    p.move(x - (ftl if tl else 0), y1)
    p.line(x + sw + (ftr if tr else 0), y1)

    # Top-right serif bracket
    if tr:
        p.line(x + sw + ftr, y1 - tip)
        p.curve(
            x + sw + ftr * 0.30, y1 - tip,
            x + sw, y1 - sh * 0.35,
            x + sw, y1 - sh,
        )

    # Bottom-right serif bracket
    if br:
        p.line(x + sw, y0 + sh)
        p.curve(
            x + sw, y0 + sh * 0.35,
            x + sw + fbr * 0.30, y0 + tip,
            x + sw + fbr, y0 + tip,
        )
        p.line(x + sw + fbr, y0)
    else:
        p.line(x + sw, y0)

    # Bottom edge (right to left)
    p.line(x - (fbl if bl else 0), y0)

    # Bottom-left serif bracket
    if bl:
        p.line(x - fbl, y0 + tip)
        p.curve(
            x - fbl * 0.30, y0 + tip,
            x, y0 + sh * 0.35,
            x, y0 + sh,
        )

    # Top-left serif bracket
    if tl:
        p.line(x, y1 - sh)
        p.curve(
            x, y1 - sh * 0.35,
            x - ftl * 0.30, y1 - tip,
            x - ftl, y1 - tip,
        )
    p.close()
    return p


def lc_stem(x, y0, y1, sw=SW_LC, top_left=True, bl=True, br=True, fl=FL_LC, sh=SH_LC):
    """Lowercase vertical stem: sharp angled left-only top wedge + baseline wedges."""
    if not top_left:
        return wedge_vstem(x, y0, y1, sw=sw, tl=False, tr=False, bl=bl, br=br, fl=fl, sh=sh)
    # Angled left-pointing triangular beak at top-left (authentic Fette Metropolis)
    p = Path()
    beak_fl = fl * 1.15
    beak_drop = 28
    p.move(x + sw, y1)
    if br:
        p.line(x + sw, y0 + sh)
        p.curve(x + sw, y0 + sh * 0.35, x + sw + fl * 0.30, y0 + TIP, x + sw + fl, y0 + TIP)
        p.line(x + sw + fl, y0)
    else:
        p.line(x + sw, y0)
    p.line(x - (fl if bl else 0), y0)
    if bl:
        p.line(x - fl, y0 + TIP)
        p.curve(x - fl * 0.30, y0 + TIP, x, y0 + sh * 0.35, x, y0 + sh)
    p.line(x, y1 - sh * 1.25)
    p.curve(x, y1 - beak_drop - 14, x - beak_fl * 0.35, y1 - beak_drop - 4, x - beak_fl, y1 - beak_drop)
    p.line(x - beak_fl, y1 - beak_drop + TIP)
    p.curve(x - beak_fl * 0.35, y1 - beak_drop * 0.3, x - 6, y1, x + 12, y1)
    p.close()
    return p


def hbar_beak_down(x0, x1, y_top, thick=THIN_CAP, beak_l=0, beak_r=110, tip=14):
    """Thin horizontal top bar with sharp concave vertical beaks hanging downward."""
    y_bot = y_top - thick
    p = Path().move(x0, y_top).line(x1, y_top)
    if beak_r > 0:
        p.line(x1, y_top - beak_r)
        p.line(x1 - tip, y_top - beak_r)
        p.curve(
            x1 - tip, y_top - beak_r * 0.40,
            x1 - beak_r * 0.45, y_bot,
            x1 - beak_r * 0.95, y_bot,
        )
    else:
        p.line(x1, y_bot)
    if beak_l > 0:
        p.line(x0 + beak_l * 0.95, y_bot)
        p.curve(
            x0 + beak_l * 0.45, y_bot,
            x0 + tip, y_top - beak_l * 0.40,
            x0 + tip, y_top - beak_l,
        )
        p.line(x0, y_top - beak_l)
    else:
        p.line(x0, y_bot)
    p.close()
    return p


def hbar_beak_up(x0, x1, y_bot, thick=THIN_CAP, beak_l=0, beak_r=120, tip=14):
    """Thin horizontal bottom bar with sharp concave vertical beaks rising upward."""
    y_top = y_bot + thick
    p = Path().move(x0, y_bot).line(x1, y_bot)
    if beak_r > 0:
        p.line(x1, y_bot + beak_r)
        p.line(x1 - tip, y_bot + beak_r)
        p.curve(
            x1 - tip, y_bot + beak_r * 0.40,
            x1 - beak_r * 0.45, y_top,
            x1 - beak_r * 0.95, y_top,
        )
    else:
        p.line(x1, y_top)
    if beak_l > 0:
        p.line(x0 + beak_l * 0.95, y_top)
        p.curve(
            x0 + beak_l * 0.45, y_top,
            x0 + tip, y_bot + beak_l * 0.40,
            x0 + tip, y_bot + beak_l,
        )
        p.line(x0, y_bot + beak_l)
    else:
        p.line(x0, y_top)
    p.close()
    return p


def hbar_beak_both(x0, x1, y_mid, thick=THIN_CAP, beak_r=65, tip=13):
    """Middle arm (for E, F) with crisp symmetrical vertical wedge flare at right."""
    yt = y_mid + thick / 2.0
    yb = y_mid - thick / 2.0
    return (
        Path()
        .move(x0, yt)
        .line(x1 - beak_r * 0.85, yt)
        .curve(x1 - beak_r * 0.35, yt, x1 - tip, y_mid + beak_r * 0.45, x1 - tip, y_mid + beak_r)
        .line(x1, y_mid + beak_r)
        .line(x1, y_mid - beak_r)
        .line(x1 - tip, y_mid - beak_r)
        .curve(x1 - tip, y_mid - beak_r * 0.45, x1 - beak_r * 0.35, yb, x1 - beak_r * 0.85, yb)
        .line(x0, yb)
        .close()
    )


def foot_serif_base(cx, y0, half_w, fl=FL_CAP, sh=SH_CAP, tip=TIP):
    """Standalone flat-bottom wedge serif cap centered at cx on y=y0."""
    x0, x1 = cx - half_w, cx + half_w
    return (
        Path()
        .move(x0 - fl, y0)
        .line(x1 + fl, y0)
        .line(x1 + fl, y0 + tip)
        .curve(x1 + fl * 0.30, y0 + tip, x1, y0 + sh * 0.35, x1, y0 + sh)
        .line(x0, y0 + sh)
        .curve(x0, y0 + sh * 0.35, x0 - fl * 0.30, y0 + tip, x0 - fl, y0 + tip)
        .close()
    )


def cap_serif_top(cx, y1, half_w, fl=FL_CAP, sh=SH_CAP, tip=TIP):
    """Standalone flat-top wedge serif cap centered at cx on y=y1."""
    x0, x1 = cx - half_w, cx + half_w
    return (
        Path()
        .move(x0 - fl, y1)
        .line(x1 + fl, y1)
        .line(x1 + fl, y1 - tip)
        .curve(x1 + fl * 0.30, y1 - tip, x1, y1 - sh * 0.35, x1, y1 - sh)
        .line(x0, y1 - sh)
        .curve(x0, y1 - sh * 0.35, x0 - fl * 0.30, y1 - tip, x0 - fl, y1 - tip)
        .close()
    )


def bowl_right(x_stem, y0, y1, x_outer, sw_right, thin_top, thin_bot=None):
    """High-contrast D/B/P/R right bowl (returns (outer_fill, inner_hole))."""
    if thin_bot is None:
        thin_bot = thin_top
    ym = (y0 + y1) / 2.0
    ry = (y1 - y0) / 2.0
    rx = x_outer - x_stem
    # Flat straight stretch before curving out so bowl feels broad & steady
    flat_x = x_stem + rx * 0.25
    curve_rx = x_outer - flat_x
    outer = (
        Path()
        .move(x_stem, y1)
        .line(flat_x, y1)
        .curve(flat_x + K * curve_rx, y1, x_outer, ym + K * ry, x_outer, ym)
        .curve(x_outer, ym - K * ry, flat_x + K * curve_rx, y0, flat_x, y0)
        .line(x_stem, y0)
        .close()
    )
    # Counter
    iy0, iy1 = y0 + thin_bot, y1 - thin_top
    iym = (iy0 + iy1) / 2.0
    iry = (iy1 - iy0) / 2.0
    ix_outer = x_outer - sw_right
    ix_flat = max(x_stem + 10, flat_x - 10)
    irx = max(20, ix_outer - ix_flat)
    hole = (
        Path()
        .move(x_stem, iy0)
        .line(ix_flat, iy0)
        .curve(ix_flat + K * irx, iy0, ix_outer, iym - K * iry, ix_outer, iym)
        .curve(ix_outer, iym + K * iry, ix_flat + K * irx, iy1, ix_flat, iy1)
        .line(x_stem, iy1)
        .close()
    )
    return outer, hole


def lc_arch(x_left_in, x_right_out, y_top, sw_right=SW_LC, thin_top=THIN_LC, join_y=360):
    """Smooth high-contrast lowercase shoulder arch (for n, m, h)."""
    x_right_in = x_right_out - sw_right
    cx_in = (x_left_in + x_right_in) / 2.0
    y_in_top = y_top - thin_top
    # Outer curve springs gently from left stem up to arch crest then down right stem
    outer = (
        Path()
        .move(x_left_in - 30, join_y + 30)
        .curve(
            x_left_in + 15, y_top - 10,
            cx_in + 10, y_top + OVS,
            cx_in + 45, y_top + OVS,
        )
        .curve(
            x_right_out - 25, y_top + OVS,
            x_right_out, y_top - 45,
            x_right_out, join_y - 30,
        )
        .line(x_right_in, join_y - 30)
        .curve(
            x_right_in, y_in_top - 18,
            x_right_in - 18, y_in_top,
            cx_in + 10, y_in_top,
        )
        .curve(
            x_left_in + 20, y_in_top,
            x_left_in, join_y + 20,
            x_left_in, join_y - 40,
        )
        .line(x_left_in - 30, join_y - 40)
        .close()
    )
    return outer


def smooth_s(x0, x1, y0, y1, sw_spine=210, thin=60, beak_top=128, beak_bot=135,
             ym_frac=0.51, sp_frac=0.52, u_in=0.30, l_in=0.33, belly_u=0.44, belly_l=0.45,
             ul_frac=0.03, bl_frac=0.02, lr_inset=0.0):
    """Bold high-contrast S-curve with heavy diagonal spine and crisp vertical beaks."""
    w = x1 - x0
    h = y1 - y0
    xm = (x0 + x1) / 2.0
    ym = y0 + h * ym_frac

    yt = y1 + OVS
    yb = y0 - OVS
    y_top_in = yt - thin
    y_bot_in = yb + thin

    tr_x = x1 - w * 0.04
    bl_x = x0 + w * bl_frac
    ul_x = x0 + w * ul_frac
    lr_x = x1 - w * lr_inset

    # Inner horizontal clearance for thick upper-left and lower-right bowls
    ul_in_x = ul_x + w * u_in
    lr_in_x = lr_x - w * l_in

    # Spine vertical band around center (ym): upper edge sits well ABOVE ym,
    # lower edge sits well BELOW ym so there is NEVER a pinch!
    sp_up = ym + sw_spine * sp_frac
    sp_dn = ym - sw_spine * sp_frac

    p = Path()
    # 1. Top-right vertical beak outer edge -> top crest -> upper-left outer belly
    p.move(tr_x, yt - beak_top)
    p.line(tr_x, yt - 10)
    p.line(tr_x - 16, yt - 10)
    p.curve(tr_x - 42, yt - 2, xm + w * 0.16, yt, xm - w * 0.02, yt)
    p.curve(x0 + w * 0.16, yt, ul_x, y1 - h * 0.10, ul_x, y1 - h * 0.27)
    # 2. Upper-left outer belly curving INWARD along BOTTOM of spine -> lower-right inner belly
    p.curve(ul_x, y1 - h * belly_u, xm - w * 0.16, sp_dn + h * 0.04, xm + w * 0.04, sp_dn)
    p.curve(lr_in_x + w * 0.02, sp_dn - h * 0.04, lr_in_x, y0 + h * 0.28, lr_in_x, y0 + h * 0.21)
    # 3. Lower-right inner belly -> bottom inner crest -> bottom-left beak inner flare
    p.curve(lr_in_x, y_bot_in + 12, xm + w * 0.08, y_bot_in, xm - w * 0.04, y_bot_in)
    p.curve(bl_x + w * 0.20, y_bot_in, bl_x + 16, yb + beak_bot * 0.36, bl_x + 16, yb + beak_bot)
    # 4. Bottom-left beak outer edge -> bottom crest -> lower-right outer belly
    p.line(bl_x, yb + beak_bot)
    p.line(bl_x, yb + 10)
    p.line(bl_x + 16, yb + 10)
    p.curve(bl_x + 44, yb + 2, xm - w * 0.18, yb, xm + w * 0.03, yb)
    p.curve(x1 - w * 0.14, yb, lr_x, y0 + h * 0.10, lr_x, y0 + h * 0.27)
    # 5. Lower-right outer belly curving INWARD along TOP of spine -> upper-left inner belly
    p.curve(lr_x, y0 + h * belly_l, xm + w * 0.16, sp_up - h * 0.04, xm - w * 0.04, sp_up)
    p.curve(ul_in_x - w * 0.02, sp_up + h * 0.04, ul_in_x, y1 - h * 0.29, ul_in_x, y1 - h * 0.22)
    # 6. Upper-left inner belly -> top inner crest -> top-right beak inner flare
    p.curve(ul_in_x, y_top_in - 10, xm - w * 0.08, y_top_in, xm + w * 0.04, y_top_in)
    p.curve(tr_x - w * 0.18, y_top_in, tr_x - 16, yt - beak_top * 0.36, tr_x - 16, yt - beak_top)
    p.close()
    return p
