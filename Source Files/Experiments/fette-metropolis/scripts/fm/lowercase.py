"""Lowercase glyphs a-z, germandbls, dieresis, and composed umlauts."""
from __future__ import annotations

from ufoLib2.objects import Component

from .primitives import (
    ASC, CAP, CURVE_LC, DESC, FL_LC, K, OVS, SH_LC, SW_LC, THIN_LC, XH,
    Path, cap_serif_top, circle, diag_band, foot_serif_base, hbar_beak_down,
    hbar_beak_up, holes, lc_arch, lc_stem, oval, paths, rect, smooth_s,
    wedge_vstem,
)


def _lc_bowl(cx, cy, rx, ry, sw_side=SW_LC, thin=CURVE_LC):
    outer = oval(cx, cy, rx, ry)
    inner = oval(cx, cy, max(28, rx - sw_side), max(28, ry - thin))
    return outer, inner


def build_lowercase(register):
    @register("a", 580)
    def g_a():
        # Double-story a matching body-detail.png: bold right stem, lush upper arch & ball,
        # wide high-contrast lower bowl with narrow vertical counter
        stem = wedge_vstem(355, 0, 360, sw=SW_LC, tl=False, tr=False, bl=False, br=True, fl=FL_LC, sh=SH_LC)
        arch = (
            Path()
            .move(537, 345)
            .curve(537, 468, 435, XH + OVS, 285, XH + OVS)
            .curve(135, XH + OVS, 52, 452, 52, 376)
            .line(195, 376)
            .curve(195, 432, 238, XH + OVS - CURVE_LC, 290, XH + OVS - CURVE_LC)
            .curve(342, XH + OVS - CURVE_LC, 355, 422, 355, 345)
            .close()
        )
        ball = circle(126, 384, 74)
        bowl_out = (
            Path()
            .move(380, 292)
            .line(250, 292)
            .curve(110, 292, 32, 230, 32, 138)
            .curve(32, 42, 114, -OVS, 248, -OVS)
            .curve(320, -OVS, 365, 24, 392, 68)
            .line(392, 292)
            .close()
        )
        bowl_hole = (
            Path()
            .move(355, 244)
            .line(270, 244)
            .curve(220, 244, 196, 200, 196, 138)
            .curve(196, 74, 222, 36, 272, 36)
            .curve(318, 36, 345, 64, 355, 102)
            .close()
        )
        return paths(stem, arch, ball, bowl_out), holes(bowl_hole)

    @register("b", 620)
    def g_b():
        stem = lc_stem(50, 0, ASC, sw=SW_LC, top_left=True, bl=True, br=False, fl=FL_LC * 0.85)
        bo, bh = _lc_bowl(330, XH / 2.0, 260, XH / 2.0 + OVS, sw_side=SW_LC, thin=CURVE_LC)
        return paths(stem, bo), holes(bh)

    @register("c", 540)
    def g_c():
        y0, y1 = -OVS, XH + OVS
        ym = XH / 2.0
        ry = (y1 - y0) / 2.0
        x_l = 35
        cx = 298
        rx_l = cx - x_l
        ix_l = x_l + SW_LC
        irx_l = cx - ix_l
        iy0, iy1 = y0 + CURVE_LC, y1 - CURVE_LC
        iry = (iy1 - iy0) / 2.0

        outer = (
            Path()
            .move(488, 380)
            .curve(488, 468, 405, y1, cx, y1)
            .curve(cx - K * rx_l, y1, x_l, ym + K * ry, x_l, ym)
            .curve(x_l, ym - K * ry, cx - K * rx_l, y0, cx, y0)
            .curve(388, y0, 458, 34, 498, 114)
            .line(458, 138)
            .curve(422, 74, 368, iy0, cx, iy0)
            .curve(cx - K * irx_l, iy0, ix_l, ym - K * iry, ix_l, ym)
            .curve(ix_l, ym + K * iry, cx - K * irx_l, iy1, cx, iy1)
            .curve(352, iy1, 380, 428, 380, 380)
            .close()
        )
        ball = circle(422, 384, 74)
        return paths(outer, ball)

    @register("d", 620)
    def g_d():
        stem = lc_stem(385, 0, ASC, sw=SW_LC, top_left=True, bl=False, br=True)
        bo, bh = _lc_bowl(290, XH / 2.0, 260, XH / 2.0 + OVS, sw_side=SW_LC, thin=CURVE_LC)
        return paths(stem, bo), holes(bh)

    @register("e", 560)
    def g_e():
        # High-crossbar Fette Metropolis 'e' (body-detail.png, Stempel)
        y0, y1 = -OVS, XH + OVS
        ym = XH / 2.0
        ry = (y1 - y0) / 2.0
        cx, rx = 285, 252
        bar_b, bar_t = 258, 308

        outer = (
            Path()
            .move(cx + rx, bar_b)
            .curve(cx + rx, ym + K * ry, cx + K * rx, y1, cx, y1)
            .curve(cx - K * rx, y1, cx - rx, ym + K * ry, cx - rx, ym)
            .curve(cx - rx, ym - K * ry, cx - K * rx, y0, cx, y0)
            .curve(cx + 138, y0, cx + 215, 36, cx + 248, 116)
            .line(cx + 206, 142)
            .curve(cx + 175, 76, cx + 112, y0 + CURVE_LC, cx + 10, y0 + CURVE_LC)
            .curve(cx - 64, y0 + CURVE_LC, cx - rx + SW_LC, 118, cx - rx + SW_LC, bar_b)
            .close()
        )
        ix_l = cx - rx + SW_LC
        ix_r = cx + rx - 156
        icx = (ix_l + ix_r) / 2.0
        irx = (ix_r - ix_l) / 2.0
        iy_t = y1 - CURVE_LC
        eye = (
            Path()
            .move(ix_l, bar_t)
            .line(ix_r, bar_t)
            .curve(ix_r, bar_t + K * (iy_t - bar_t), icx + K * irx, iy_t, icx, iy_t)
            .curve(icx - K * irx, iy_t, ix_l, bar_t + K * (iy_t - bar_t), ix_l, bar_t)
            .close()
        )
        return paths(outer), holes(eye)

    @register("f", 435)
    def g_f():
        # Rightward arch matching body-detail.png ("für", "Erfordernis")
        stem = wedge_vstem(110, 0, 565, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC + 10, sh=SH_LC)
        hook = (
            Path()
            .move(110, 535)
            .curve(110, 680, 198, ASC + OVS, 322, ASC + OVS)
            .curve(398, ASC + OVS, 445, 705, 445, 646)
            .line(325, 646)
            .curve(325, 685, 310, ASC + OVS - CURVE_LC, 298, ASC + OVS - CURVE_LC)
            .curve(292, ASC + OVS - CURVE_LC, 292, 640, 292, 535)
            .close()
        )
        ball = circle(382, 642, 70)
        bar = rect(30, XH - THIN_LC, 395, XH)
        return paths(stem, hook, ball, bar)

    @register("g", 590)
    def g_g():
        bowl_y0 = 28
        bowl_cy = (bowl_y0 + XH + OVS) / 2.0
        bowl_ry = (XH + OVS - bowl_y0) / 2.0
        bo, bh = _lc_bowl(265, bowl_cy, 232, bowl_ry, sw_side=164, thin=CURVE_LC)
        desc = (
            Path()
            .move(365, XH)
            .line(547, XH)
            .line(547, 55)
            .curve(547, -125, 428, DESC - OVS, 255, DESC - OVS)
            .curve(118, DESC - OVS, 52, -162, 52, -96)
            .line(178, -96)
            .curve(178, -142, 212, DESC - OVS + CURVE_LC, 268, DESC - OVS + CURVE_LC)
            .curve(345, DESC - OVS + CURVE_LC, 365, -75, 365, 55)
            .close()
        )
        ball = circle(116, -98, 66)
        ear = wedge_vstem(365, 395, XH, sw=SW_LC, tl=False, tr=True, bl=False, br=False, fl=40, sh=38)
        return paths(bo, desc, ball, ear), holes(bh)

    @register("h", 620)
    def g_h():
        l = lc_stem(50, 0, ASC, sw=SW_LC, top_left=True, bl=True, br=True)
        r = wedge_vstem(385, 0, 355, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC, sh=SH_LC)
        sh = lc_arch(232, 567, XH, sw_right=SW_LC, thin_top=CURVE_LC, join_y=335)
        return paths(l, r, sh)

    @register("i", 325)
    def g_i():
        stem = lc_stem(70, 0, XH, sw=SW_LC, top_left=True, bl=True, br=True)
        dot = circle(161, 655, 82)
        return paths(stem, dot)

    @register("j", 355)
    def g_j():
        stem = lc_stem(145, 0, XH, sw=SW_LC, top_left=True, bl=False, br=False)
        hook = (
            Path()
            .move(327, 40)
            .line(327, -20)
            .curve(327, -145, 245, DESC - OVS, 120, DESC - OVS)
            .curve(35, DESC - OVS, -12, -162, -12, -98)
            .line(110, -98)
            .curve(110, -140, 126, DESC - OVS + CURVE_LC, 142, DESC - OVS + CURVE_LC)
            .curve(150, DESC - OVS + CURVE_LC, 145, -88, 145, 40)
            .close()
        )
        ball = circle(52, -100, 66)
        dot = circle(236, 655, 82)
        return paths(stem, hook, ball, dot)

    @register("k", 605)
    def g_k():
        stem = lc_stem(50, 0, ASC, sw=SW_LC, top_left=True, bl=True, br=True)
        upper = diag_band(420, 498, XH, 195, 273, 215)
        u_ser = cap_serif_top(459, XH, 39, fl=50, sh=44)
        lower = diag_band(235, 405, 320, 405, 585, 0)
        l_ser = foot_serif_base(495, 0, 90, fl=48, sh=46)
        return paths(stem, upper, u_ser, lower, l_ser)

    @register("l", 325)
    def g_l():
        return paths(lc_stem(70, 0, ASC, sw=SW_LC, top_left=True, bl=True, br=True))

    @register("m", 910)
    def g_m():
        sw = 172
        l = lc_stem(50, 0, XH, sw=sw, top_left=True, bl=True, br=True, fl=44, sh=SH_LC)
        m = wedge_vstem(365, 0, 355, sw=sw, tl=False, tr=False, bl=True, br=True, fl=42, sh=SH_LC)
        r = wedge_vstem(680, 0, 355, sw=sw, tl=False, tr=False, bl=True, br=True, fl=44, sh=SH_LC)
        s1 = lc_arch(222, 537, XH, sw_right=sw, thin_top=CURVE_LC, join_y=335)
        s2 = lc_arch(537, 852, XH, sw_right=sw, thin_top=CURVE_LC, join_y=335)
        return paths(l, m, r, s1, s2)

    @register("n", 620)
    def g_n():
        l = lc_stem(50, 0, XH, sw=SW_LC, top_left=True, bl=True, br=True)
        r = wedge_vstem(385, 0, 355, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC, sh=SH_LC)
        sh = lc_arch(232, 567, XH, sw_right=SW_LC, thin_top=CURVE_LC, join_y=335)
        return paths(l, r, sh)

    @register("o", 600)
    def g_o():
        bo, bh = _lc_bowl(300, XH / 2.0, 265, XH / 2.0 + OVS, sw_side=186, thin=CURVE_LC)
        return paths(bo), holes(bh)

    @register("p", 620)
    def g_p():
        stem = lc_stem(50, DESC, XH, sw=SW_LC, top_left=True, bl=True, br=True)
        bo, bh = _lc_bowl(330, XH / 2.0, 260, XH / 2.0 + OVS, sw_side=SW_LC, thin=CURVE_LC)
        return paths(stem, bo), holes(bh)

    @register("q", 620)
    def g_q():
        bo, bh = _lc_bowl(290, XH / 2.0, 260, XH / 2.0 + OVS, sw_side=SW_LC, thin=CURVE_LC)
        stem = wedge_vstem(385, DESC, XH, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC, sh=SH_LC)
        return paths(bo, stem), holes(bh)

    @register("r", 455)
    def g_r():
        # Flush top ball terminal matching body-detail.png ("erstes", "ihrer")
        stem = lc_stem(50, 0, XH, sw=SW_LC, top_left=True, bl=True, br=True)
        ball_r = 72
        ball_cy = XH + OVS - ball_r
        arm = (
            Path()
            .move(200, 325)
            .curve(235, 448, 305, XH + OVS, 380, XH + OVS)
            .line(380, ball_cy)
            .line(325, ball_cy)
            .curve(305, 452, 285, 462, 268, 462)
            .curve(244, 462, 232, 412, 232, 325)
            .close()
        )
        ball = circle(380, ball_cy, ball_r)
        return paths(stem, arm, ball)

    @register("s", 495)
    def g_s():
        return paths(smooth_s(30, 465, 0, XH, sw_spine=172, thin=CURVE_LC, beak_top=96, beak_bot=102))

    @register("t", 450)
    def g_t():
        # Authentic Fette Metropolis 't' (Stempel, Aktien)
        stem = (
            Path()
            .move(105, 595)
            .line(287, 658)
            .line(287, 110)
            .curve(287, 56, 308, 38, 348, 38)
            .curve(382, 38, 408, 52, 434, 78)
            .line(446, 38)
            .curve(406, -OVS, 348, -OVS, 280, -OVS)
            .curve(165, -OVS, 105, 38, 105, 138)
            .close()
        )
        bar = rect(20, XH - THIN_LC, 422, XH)
        return paths(stem, bar)

    @register("u", 620)
    def g_u():
        l = lc_stem(50, 150, XH, sw=SW_LC, top_left=True, bl=False, br=False)
        r = lc_stem(385, 0, XH, sw=SW_LC, top_left=True, bl=False, br=True)
        bot = (
            Path()
            .move(50, 175)
            .curve(50, 45, 120, -OVS, 250, -OVS)
            .curve(332, -OVS, 385, 28, 415, 88)
            .line(415, 170)
            .line(385, 170)
            .curve(385, 82, 340, CURVE_LC - OVS, 285, CURVE_LC - OVS)
            .curve(244, CURVE_LC - OVS, 232, 72, 232, 175)
            .close()
        )
        return paths(l, r, bot)

    @register("v", 560)
    def g_v():
        l = diag_band(45, 228, XH, 232, 325, 0)
        r = diag_band(432, 510, XH, 250, 325, 0)
        sl = cap_serif_top(136, XH, 91, fl=46, sh=44)
        sr = cap_serif_top(471, XH, 39, fl=48, sh=44)
        return paths(l, r, sl, sr)

    @register("w", 820)
    def g_w():
        s1 = diag_band(40, 205, XH, 175, 275, 0)
        s2 = diag_band(360, 430, XH, 208, 275, 0)
        s3 = diag_band(358, 520, XH, 500, 598, 0)
        s4 = diag_band(686, 756, XH, 530, 598, 0)
        t1 = cap_serif_top(122, XH, 82, fl=42, sh=42)
        t2 = cap_serif_top(438, XH, 78, fl=34, sh=40)
        t3 = cap_serif_top(721, XH, 35, fl=46, sh=42)
        return paths(s1, s2, s3, s4, t1, t2, t3)

    @register("x", 560)
    def g_x():
        heavy = diag_band(50, 232, XH, 328, 510, 0)
        thin = diag_band(430, 506, XH, 54, 130, 0)
        st1 = cap_serif_top(141, XH, 91, fl=46, sh=42)
        st2 = cap_serif_top(468, XH, 38, fl=48, sh=42)
        sb1 = foot_serif_base(92, 0, 38, fl=48, sh=42)
        sb2 = foot_serif_base(419, 0, 91, fl=46, sh=42)
        return paths(heavy, thin, st1, st2, sb1, sb2)

    @register("y", 560)
    def g_y():
        l = diag_band(45, 228, XH, 225, 328, 0)
        r = diag_band(432, 510, XH, 250, 322, 0)
        tail = (
            Path()
            .move(322, 20)
            .curve(278, -102, 208, DESC - OVS, 112, DESC - OVS)
            .curve(48, DESC - OVS, 18, -166, 18, -106)
            .line(134, -106)
            .curve(134, -146, 160, DESC - OVS + 48, 196, -135)
            .curve(226, -124, 246, -60, 260, 20)
            .close()
        )
        ball = circle(78, -114, 62)
        sl = cap_serif_top(136, XH, 91, fl=46, sh=44)
        sr = cap_serif_top(471, XH, 39, fl=48, sh=44)
        return paths(l, r, tail, ball, sl, sr)

    @register("z", 520)
    def g_z():
        top = hbar_beak_down(35, 480, XH, thick=THIN_LC, beak_l=102, beak_r=0, tip=14)
        diag = diag_band(298, 480, XH, 30, 212, 0)
        bot = hbar_beak_up(30, 485, 0, thick=THIN_LC, beak_l=0, beak_r=110, tip=14)
        return paths(top, diag, bot)

    @register("germandbls", 635)
    def g_germandbls():
        # German Antiqua ß matching body-detail.png ("äußeren")
        stem = wedge_vstem(50, 0, 565, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC, sh=SH_LC)
        body = (
            Path()
            .move(50, 545)
            .curve(50, 682, 168, ASC + OVS, 325, ASC + OVS)
            .curve(478, ASC + OVS, 552, 678, 552, 582)
            .curve(552, 498, 488, 444, 405, 420)
            .curve(520, 386, 598, 306, 598, 192)
            .curve(598, 56, 492, -OVS, 350, -OVS)
            .curve(288, -OVS, 250, 8, 222, 28)
            .line(234, 72)
            .curve(262, 52, 294, CURVE_LC - OVS, 330, CURVE_LC - OVS)
            .curve(386, CURVE_LC - OVS, 420, 94, 420, 194)
            .curve(420, 296, 368, 380, 285, 396)
            .line(285, 438)
            .curve(358, 452, 400, 505, 400, 582)
            .curve(400, 658, 362, ASC + OVS - CURVE_LC, 308, ASC + OVS - CURVE_LC)
            .curve(255, ASC + OVS - CURVE_LC, 232, 646, 232, 545)
            .close()
        )
        return paths(stem, body)

    # --- dieresis marks & composed umlauts ----------------------------------
    @register("dieresis", 340)
    def g_dieresis():
        return paths(circle(84, 642, 66), circle(256, 642, 66))

    @register("dieresis.cap", 420)
    def g_dieresis_cap():
        return paths(circle(105, 825, 66), circle(315, 825, 66))


def make_umlaut_fn(base_name: str, cap: bool = False):
    dia = "dieresis.cap" if cap else "dieresis"

    def fn():
        return [
            Component(baseGlyph=base_name, transformation=(1, 0, 0, 1, 0, 0)),
            Component(baseGlyph=dia, transformation=(1, 0, 0, 1, 0, 0)),
        ]

    return fn
