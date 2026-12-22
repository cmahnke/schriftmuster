"""Lowercase glyphs a-z, germandbls, dieresis, and composed umlauts."""
from __future__ import annotations

from ufoLib2.objects import Component

from .primitives import (
    ASC, CAP, CURVE_LC, DESC, FL_LC, K, OVS, SH_LC, SW_LC, THIN_LC, XH,
    Path, cap_serif_top, circle, diag_band, foot_serif_base, hbar_beak_down,
    hbar_beak_up, holes, lc_arch, lc_stem, oval, paths, poly, rect, smooth_s,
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
        stem = wedge_vstem(355, 0, 360, sw=SW_LC, tl=False, tr=False, bl=False, br=True, fl=80, sh=85)
        arch = (
            Path()
            .move(537, 345)
            .curve(537, 468, 435, XH + OVS, 285, XH + OVS)
            .curve(130, XH + OVS, 105, 452, 105, 380)
            .line(195, 376)
            .curve(195, 432, 238, XH + OVS - CURVE_LC, 290, XH + OVS - CURVE_LC)
            .curve(342, XH + OVS - CURVE_LC, 355, 422, 355, 345)
            .close()
        )
        ball = circle(190, 365, 80)
        bowl_out = (
            Path()
            .move(380, 315)
            .line(250, 315)
            .curve(105, 315, 32, 250, 32, 138)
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
        # Thick crescent: heavy left wall (265u) + thick top/bottom (88u),
        # vertical top beak (no ball knob) matching specimen terminals.
        y0, y1 = -OVS, XH + OVS
        ym = XH / 2.0
        ry = (y1 - y0) / 2.0
        x_l = 35
        cx = 298
        rx_l = cx - x_l
        ix_l = x_l + 295
        irx_l = cx - ix_l
        iy0, iy1 = y0 + 120, y1 - 72
        iry = (iy1 - iy0) / 2.0

        outer = (
            Path()
            .move(485, 415)
            .line(485, 440)
            .curve(485, 468, 405, y1, cx, y1)
            .curve(cx - K * rx_l, y1, x_l, ym + K * ry, x_l, ym)
            .curve(x_l, ym - K * ry, cx - K * rx_l, y0, cx, y0)
            .curve(388, y0, 440, 30, 480, 100)
            .line(445, 125)
            .curve(422, 74, 368, iy0, cx, iy0)
            .curve(cx - K * irx_l, iy0, ix_l, ym - K * iry, ix_l, ym)
            .curve(ix_l, ym + K * iry, cx - K * irx_l, iy1, cx, iy1)
            .curve(352, iy1, 380, 428, 400, 385)
            .line(485, 415)
            .close()
        )
        return paths(outer)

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
        bo, bh = _lc_bowl(250, bowl_cy, 260, bowl_ry, sw_side=185, thin=CURVE_LC)
        # Closed lower loop with enclosed counter (specimen double-story g),
        # right stem band descending into the loop's right side + ball terminal.
        ring_outer = oval(285, -90, 160, 115)
        ring_hole = oval(255, -120, 105, 42)
        stem_band = (
            Path()
            .move(365, XH)
            .line(547, XH)
            .line(547, -20)
            .curve(547, -110, 475, -175, 385, -195)
            .line(365, -110)
            .close()
        )
        ball = circle(95, -115, 55)
        # Filler bridge merging bowl bottom into loop top (no pocket counter)
        filler = rect(240, -5, 370, 60)
        ear = wedge_vstem(365, 395, XH, sw=SW_LC, tl=False, tr=True, bl=False, br=False, fl=40, sh=38)
        return paths(bo, ring_outer, stem_band, ball, ear, filler), holes(bh, ring_hole)

    @register("h", 620)
    def g_h():
        l = lc_stem(50, 0, ASC, sw=SW_LC, top_left=True, bl=True, br=True)
        r = wedge_vstem(385, 0, 355, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC, sh=SH_LC)
        sh = lc_arch(232, 567, XH, sw_right=SW_LC, thin_top=CURVE_LC, join_y=335)
        # Baseline serif bridge: specimen feet touch under ink spread,
        # enclosing the arch counter (holes_ref=1 in best & median refs).
        bridge = rect(305, 0, 340, 16)
        return paths(l, r, sh, bridge)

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
        upper = diag_band(400, 525, XH, 180, 290, 215)
        u_ser = cap_serif_top(459, XH, 39, fl=50, sh=44)
        lower = diag_band(220, 430, 320, 390, 610, 0)
        l_ser = foot_serif_base(495, 0, 90, fl=48, sh=46)
        return paths(stem, upper, u_ser, lower, l_ser)

    @register("l", 325)
    def g_l():
        return paths(lc_stem(70, 0, ASC, sw=SW_LC, top_left=True, bl=True, br=True))

    @register("m", 910)
    def g_m():
        sw = 218
        l = lc_stem(50, 0, XH, sw=sw, top_left=True, bl=True, br=True, fl=44, sh=SH_LC)
        m = wedge_vstem(365, 0, 355, sw=sw, tl=False, tr=False, bl=True, br=True, fl=42, sh=SH_LC)
        r = wedge_vstem(680, 0, 355, sw=sw, tl=False, tr=False, bl=True, br=True, fl=44, sh=SH_LC)
        s1 = lc_arch(222, 537, XH, sw_right=sw, thin_top=76, join_y=335)
        s2 = lc_arch(537, 852, XH, sw_right=sw, thin_top=76, join_y=335)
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
        stem = lc_stem(50, 0, XH, sw=235, top_left=True, bl=True, br=True)
        ball_r = 90
        ball_cy = XH + OVS - ball_r
        arm = (
            Path()
            .move(220, 325)
            .curve(250, 448, 320, XH + OVS, 405, XH + OVS)
            .line(405, ball_cy)
            .line(345, ball_cy)
            .curve(325, 452, 302, 462, 285, 462)
            .curve(258, 462, 248, 412, 248, 325)
            .close()
        )
        ball = circle(405, ball_cy, ball_r)
        return paths(stem, arm, ball)

    @register("s", 495)
    def g_s():
        return paths(smooth_s(30, 465, 0, XH, sw_spine=285, thin=65, beak_top=210, beak_bot=135,
                              ym_frac=0.50, sp_frac=0.60, u_in=0.48, l_in=0.40, belly_u=0.60, belly_l=0.70,
                              lr_inset=0.05))

    @register("t", 450)
    def g_t():
        # Fat blocky Fette Metropolis 't': massive stem, low crossbar, blunt foot
        stem = (
            Path()
            .move(25, 600)
            .line(330, 665)
            .line(330, 120)
            .curve(330, 45, 355, 28, 398, 28)
            .curve(430, 28, 460, 48, 480, 80)
            .line(480, 28)
            .curve(445, -OVS, 350, -OVS, 255, -OVS)
            .curve(140, -OVS, 10, 25, 25, 150)
            .close()
        )
        bar = rect(0, 312, 390, 400)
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
            .curve(385, 95, 340, 72, 285, 72)
            .curve(244, 72, 232, 85, 232, 175)
            .close()
        )
        return paths(l, r, bot)

    @register("v", 560)
    def g_v():
        l = diag_band(-45, 235, XH, 282, 322, 0)
        r = diag_band(360, 585, XH, 262, 268, 0)
        sl = cap_serif_top(136, XH, 91, fl=46, sh=44)
        sr = cap_serif_top(470, XH, 70, fl=48, sh=44)
        return paths(l, r, sl, sr)

    @register("w", 820)
    def g_w():
        s1 = diag_band(-18, 262, XH, 195, 288, 0)
        s2 = diag_band(345, 428, XH, 248, 270, 0)
        s3 = diag_band(350, 560, XH, 508, 538, 0)
        s4 = diag_band(655, 750, XH, 538, 518, 0)
        t1 = cap_serif_top(122, XH, 82, fl=105, sh=120)
        t2 = cap_serif_top(438, XH, 78, fl=85, sh=55)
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
        top = hbar_beak_down(35, 480, XH, thick=70, beak_l=230, beak_r=125, tip=14)
        diag = diag_band(190, 495, XH, 0, 245, 0)
        bot = hbar_beak_up(30, 475, 0, thick=70, beak_l=115, beak_r=132, tip=14)
        return paths(top, diag, bot)

    @register("germandbls", 635)
    def g_germandbls():
        # German Antiqua ß matching body-detail.png ("äußeren")
        stem = wedge_vstem(50, 0, 565, sw=SW_LC, tl=False, tr=False, bl=True, br=True, fl=FL_LC, sh=SH_LC)
        body = (
            Path()
            .move(50, 545)
            .curve(50, 682, 168, ASC + OVS, 325, ASC + OVS)
            .curve(440, 759, 465, 678, 465, 582)
            .curve(465, 498, 455, 444, 360, 435)
            .curve(500, 400, 590, 315, 590, 195)
            .curve(590, 56, 360, -OVS, 300, -OVS)
            .curve(288, -OVS, 250, 8, 222, 28)
            .line(234, 72)
            .curve(262, 52, 294, CURVE_LC - OVS, 330, CURVE_LC - OVS)
            .curve(386, CURVE_LC - OVS, 420, 94, 420, 194)
            .curve(415, 300, 370, 390, 270, 415)
            .line(255, 445)
            .curve(360, 460, 400, 505, 400, 582)
            .curve(400, 658, 362, ASC + OVS - CURVE_LC, 308, ASC + OVS - CURVE_LC)
            .curve(255, ASC + OVS - CURVE_LC, 232, 646, 232, 545)
            .close()
        )
        return paths(stem, body)

    # --- dieresis marks & composed umlauts ----------------------------------
    @register("dieresis", 340)
    def g_dieresis():
        return paths(circle(84, 642, 80), circle(256, 642, 80))

    @register("dieresis.cap", 420)
    def g_dieresis_cap():
        return paths(circle(105, 825, 80), circle(315, 825, 80))


def make_umlaut_fn(base_name: str, cap: bool = False):
    dia = "dieresis.cap" if cap else "dieresis"

    def fn():
        return [
            Component(baseGlyph=base_name, transformation=(1, 0, 0, 1, 0, 0)),
            Component(baseGlyph=dia, transformation=(1, 0, 0, 1, 0, 0)),
        ]

    return fn
