"""Capital glyphs A-Z for Fette Metropolis (1928 D. Stempel AG revival)."""
from __future__ import annotations

from .primitives import (
    CAP, CURVE_CAP, FL_CAP, K, OVS, SH_CAP, SW_CAP, THIN_CAP, TIP,
    Path, bowl_right, cap_serif_top, circle, diag_band, foot_serif_base,
    hbar_beak_both, hbar_beak_down, hbar_beak_up, holes, oval, paths,
    rect, smooth_s, wedge_vstem,
)


def _c_body(x_left, x_right, y0, y1, sw_left, thin, beak_top=150, beak_bot=90, tip=16):
    """Extra-bold high-contrast C crescent with sharp vertical top beak."""
    ym = (y0 + y1) / 2.0
    ry = (y1 - y0) / 2.0
    cx = (x_left + x_right) / 2.0 + 24
    rx_l = cx - x_left
    rx_r = x_right - cx

    ix_l = x_left + sw_left
    irx_l = cx - ix_l
    iy1 = y1 - thin
    iy0 = y0 + thin
    iry = (iy1 - iy0) / 2.0

    p = Path()
    p.move(x_right, y1 - beak_top)
    p.line(x_right, y1 - 10)
    p.line(x_right - tip, y1 - 10)
    p.curve(x_right - 48, y1, cx + rx_r * 0.45, y1, cx, y1)
    p.curve(cx - K * rx_l, y1, x_left, ym + K * ry, x_left, ym)
    p.curve(x_left, ym - K * ry, cx - K * rx_l, y0, cx, y0)
    p.curve(cx + rx_r * 0.55, y0, x_right - 32, y0 + 12, x_right, y0 + beak_bot)
    p.line(x_right - 22, y0 + beak_bot + 16)
    p.curve(x_right - 48, iy0 + 8, cx + rx_r * 0.40, iy0, cx, iy0)
    p.curve(cx - K * irx_l, iy0, ix_l, ym - K * iry, ix_l, ym)
    p.curve(ix_l, ym + K * iry, cx - K * irx_l, iy1, cx, iy1)
    p.curve(cx + rx_r * 0.35, iy1, x_right - tip, y1 - beak_top * 0.38, x_right - tip, y1 - beak_top)
    p.close()
    return p


def build_capitals(register):
    @register("A", 720)
    def g_A():
        # Sturdy left leg (~96u), massive right leg (~215u), crisp low crossbar
        left = diag_band(295, 392, CAP, 60, 156, 0)
        right = diag_band(290, 488, CAP, 445, 660, 0)
        bar = rect(115, 175, 530, 175 + THIN_CAP)
        f_l = foot_serif_base(108, 0, 48, fl=58, sh=54)
        f_r = foot_serif_base(552, 0, 108, fl=58, sh=54)
        return paths(left, right, bar, f_l, f_r)

    @register("B", 700)
    def g_B():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=False, bl=True, br=False)
        uo, uh = bowl_right(240, 355, CAP, 635, sw_right=192, thin_top=THIN_CAP, thin_bot=46)
        lo, lh = bowl_right(240, 0, 400, 675, sw_right=208, thin_top=48, thin_bot=THIN_CAP)
        return paths(stem, uo, lo), holes(uh, lh)

    @register("C", 680)
    def g_C():
        return paths(_c_body(40, 635, -OVS, CAP + OVS, sw_left=258, thin=86, beak_top=175, beak_bot=110))

    @register("D", 750)
    def g_D():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=False, bl=True, br=False)
        bo, bh = bowl_right(240, 0, CAP, 715, sw_right=218, thin_top=CURVE_CAP, thin_bot=CURVE_CAP)
        return paths(stem, bo), holes(bh)

    @register("E", 640)
    def g_E():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=False, bl=True, br=False)
        top = hbar_beak_down(235, 605, CAP, thick=THIN_CAP, beak_l=0, beak_r=128)
        mid = hbar_beak_both(235, 545, 368, thick=THIN_CAP, beak_r=72)
        bot = hbar_beak_up(235, 620, 0, thick=THIN_CAP, beak_l=0, beak_r=142)
        return paths(stem, top, mid, bot)

    @register("F", 610)
    def g_F():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=False, bl=True, br=True)
        top = hbar_beak_down(235, 585, CAP, thick=THIN_CAP, beak_l=0, beak_r=128)
        mid = hbar_beak_both(235, 525, 365, thick=THIN_CAP, beak_r=72)
        return paths(stem, top, mid)

    @register("G", 720)
    def g_G():
        # Seamless C-body + sturdy lower-right stem with crisp horizontal serifed lip
        y0, y1 = -OVS, CAP + OVS
        ym = CAP / 2.0
        ry = (y1 - y0) / 2.0
        x_l, x_r = 40, 640
        cx = 368
        rx_l = cx - x_l
        rx_r = x_r - cx
        ix_l = x_l + 258
        irx_l = cx - ix_l
        iy1 = y1 - 86
        iy0 = y0 + 86
        iry = (iy1 - iy0) / 2.0
        tip = 16
        beak_top = 160

        body = (
            Path()
            .move(x_r, y1 - beak_top)
            .line(x_r, y1 - 10)
            .line(x_r - tip, y1 - 10)
            .curve(x_r - 48, y1, cx + rx_r * 0.45, y1, cx, y1)
            .curve(cx - K * rx_l, y1, x_l, ym + K * ry, x_l, ym)
            .curve(x_l, ym - K * ry, cx - K * rx_l, y0, cx, y0)
            .curve(cx + 120, y0, 560, 12, 645, 50)
            .line(645, 330)
            .line(450, 330)
            .line(450, 72)
            .curve(425, iy0, cx + 20, iy0, cx, iy0)
            .curve(cx - K * irx_l, iy0, ix_l, ym - K * iry, ix_l, ym)
            .curve(ix_l, ym + K * iry, cx - K * irx_l, iy1, cx, iy1)
            .curve(cx + rx_r * 0.35, iy1, x_r - tip, y1 - beak_top * 0.38, x_r - tip, y1 - beak_top)
            .close()
        )
        # Crisp top bilateral serif lip on the G spur + clean bottom-right wedge corner
        lip = cap_serif_top(548, 330, 98, fl=66, sh=54)
        foot = wedge_vstem(450, 0, 260, sw=195, tl=False, tr=False, bl=False, br=True, fl=42, sh=46)
        return paths(body, lip, foot)

    @register("H", 780)
    def g_H():
        l = wedge_vstem(60, 0, CAP, sw=SW_CAP)
        r = wedge_vstem(510, 0, CAP, sw=SW_CAP)
        bar = rect(240, 345, 540, 345 + THIN_CAP)
        return paths(l, r, bar)

    @register("I", 350)
    def g_I():
        return paths(wedge_vstem(70, 0, CAP, sw=SW_CAP))

    @register("J", 530)
    def g_J():
        stem = wedge_vstem(285, 210, CAP, sw=SW_CAP, tl=True, tr=True, bl=False, br=False)
        hook = (
            Path()
            .move(497, 240)
            .curve(497, 76, 395, -OVS, 248, -OVS)
            .curve(108, -OVS, 35, 64, 35, 148)
            .line(170, 148)
            .curve(170, 90, 200, 48, 248, 48)
            .curve(278, 48, 285, 98, 285, 240)
            .close()
        )
        ball = circle(112, 152, 78)
        return paths(stem, hook, ball)

    @register("K", 730)
    def g_K():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP)
        upper = diag_band(505, 595, CAP, 215, 305, 295)
        u_ser = cap_serif_top(550, CAP, 45, fl=58, sh=52)
        lower = diag_band(260, 448, 445, 480, 690, 0)
        l_ser = foot_serif_base(585, 0, 105, fl=54, sh=54)
        return paths(stem, upper, u_ser, lower, l_ser)

    @register("L", 610)
    def g_L():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=True, bl=True, br=False)
        bot = hbar_beak_up(235, 580, 0, thick=THIN_CAP, beak_l=0, beak_r=150)
        return paths(stem, bot)

    @register("M", 920)
    def g_M():
        # Headline "MIT": sturdy left stem (~94u), heavy down diag, sturdy up diag (~84u),
        # massive right stem (SW_CAP)
        l_stem = wedge_vstem(60, 0, CAP, sw=118, tl=True, tr=False, bl=True, br=True, fl=42, sh=54)
        d1 = diag_band(40, 325, CAP, 400, 505, 0)
        d2 = diag_band(600, 735, CAP, 450, 505, 0)
        r_stem = wedge_vstem(648, 0, CAP, sw=SW_CAP, tl=False, tr=True, bl=True, br=True, fl=45, sh=54)
        return paths(l_stem, d1, d2, r_stem)

    @register("N", 760)
    def g_N():
        # Headline "HALTEN": sturdy ~90u stems + massive diagonal
        l_stem = wedge_vstem(60, 0, CAP, sw=118, tl=True, tr=False, bl=True, br=True, fl=58, sh=54)
        diag = diag_band(50, 300, CAP, 465, 695, 0)
        r_stem = wedge_vstem(600, 0, CAP, sw=118, tl=True, tr=True, bl=False, br=False, fl=58, sh=54)
        return paths(l_stem, diag, r_stem)

    @register("O", 760)
    def g_O():
        outer = oval(380, CAP / 2.0, 345, CAP / 2.0 + OVS)
        inner = oval(380, CAP / 2.0, 345 - 216, CAP / 2.0 + OVS - CURVE_CAP)
        return paths(outer), holes(inner)

    @register("P", 670)
    def g_P():
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=False, bl=True, br=True)
        bo, bh = bowl_right(240, 290, CAP, 640, sw_right=202, thin_top=THIN_CAP, thin_bot=THIN_CAP)
        return paths(stem, bo), holes(bh)

    @register("Q", 760)
    def g_Q():
        outer = oval(380, CAP / 2.0, 345, CAP / 2.0 + OVS)
        inner = oval(380, CAP / 2.0, 345 - 216, CAP / 2.0 + OVS - CURVE_CAP)
        tail = (
            Path()
            .move(405, 88)
            .curve(490, 35, 585, -45, 735, -92)
            .line(718, -142)
            .curve(545, -130, 425, -62, 335, 22)
            .close()
        )
        return paths(outer, tail), holes(inner)

    @register("R", 730)
    def g_R():
        # Headline "SCHRITT", "DER"
        stem = wedge_vstem(60, 0, CAP, sw=SW_CAP, tl=True, tr=False, bl=True, br=True)
        bo, bh = bowl_right(240, 315, CAP, 640, sw_right=198, thin_top=THIN_CAP, thin_bot=THIN_CAP)
        leg = (
            Path()
            .move(345, 355)
            .line(520, 338)
            .curve(578, 232, 610, 102, 658, 34)
            .curve(672, 16, 694, 14, 722, 14)
            .line(722, 0)
            .line(488, 0)
            .curve(452, 82, 412, 228, 338, 325)
            .close()
        )
        return paths(stem, bo, leg), holes(bh)

    @register("S", 640)
    def g_S():
        return paths(smooth_s(30, 610, 0, CAP, sw_spine=300, thin=68, beak_top=230, beak_bot=230,
                              ym_frac=0.50, sp_frac=0.63, u_in=0.48, l_in=0.44, belly_u=0.58, belly_l=0.58))

    @register("T", 680)
    def g_T():
        stem = wedge_vstem(234, 0, CAP, sw=SW_CAP, tl=False, tr=False, bl=True, br=True, fl=74, sh=62)
        top = hbar_beak_down(25, 655, CAP, thick=THIN_CAP, beak_l=132, beak_r=132)
        return paths(stem, top)

    @register("U", 740)
    def g_U():
        l_stem = wedge_vstem(60, 225, CAP, sw=SW_CAP, tl=True, tr=True, bl=False, br=False)
        r_stem = wedge_vstem(586, 225, CAP, sw=94, tl=True, tr=True, bl=False, br=False, fl=58, sh=54)
        bot = (
            Path()
            .move(60, 245)
            .curve(60, 78, 185, -OVS, 380, -OVS)
            .curve(555, -OVS, 680, 78, 680, 245)
            .line(586, 245)
            .curve(586, 110, 505, CURVE_CAP - OVS, 410, CURVE_CAP - OVS)
            .curve(310, CURVE_CAP - OVS, 272, 115, 272, 245)
            .close()
        )
        return paths(l_stem, r_stem, bot)

    @register("V", 720)
    def g_V():
        l = diag_band(32, 290, CAP, 325, 405, 0)
        r = diag_band(520, 715, CAP, 330, 365, 0)
        sl = cap_serif_top(155, CAP, 122, fl=52, sh=54)
        sr = cap_serif_top(610, CAP, 50, fl=58, sh=54)
        return paths(l, r, sl, sr)

    @register("W", 980)
    def g_W():
        s1 = diag_band(20, 300, CAP, 275, 325, 0)
        s2 = diag_band(415, 540, CAP, 275, 332, 0)
        s3 = diag_band(440, 665, CAP, 632, 685, 0)
        s4 = diag_band(795, 905, CAP, 648, 665, 0)
        t1 = cap_serif_top(175, CAP, 135, fl=100, sh=240)
        t2 = cap_serif_top(532, CAP, 100, fl=95, sh=90)
        t3 = cap_serif_top(890, CAP, 58, fl=58, sh=170)
        return paths(s1, s2, s3, s4, t1, t2, t3)

    @register("X", 730)
    def g_X():
        heavy = diag_band(65, 280, CAP, 450, 665, 0)
        thin = diag_band(565, 658, CAP, 72, 165, 0)
        st1 = cap_serif_top(172, CAP, 107, fl=54, sh=52)
        st2 = cap_serif_top(611, CAP, 46, fl=58, sh=52)
        sb1 = foot_serif_base(118, 0, 46, fl=58, sh=52)
        sb2 = foot_serif_base(557, 0, 107, fl=54, sh=52)
        return paths(heavy, thin, st1, st2, sb1, sb2)

    @register("Y", 710)
    def g_Y():
        l = diag_band(60, 272, CAP, 250, 460, 305)
        r = diag_band(558, 650, CAP, 370, 460, 305)
        stem = wedge_vstem(249, 0, 360, sw=SW_CAP, tl=False, tr=False, bl=True, br=True, fl=70, sh=60)
        sl = cap_serif_top(166, CAP, 106, fl=54, sh=52)
        sr = cap_serif_top(604, CAP, 46, fl=58, sh=52)
        return paths(l, r, stem, sl, sr)

    @register("Z", 660)
    def g_Z():
        top = hbar_beak_down(40, 620, CAP, thick=80, beak_l=150, beak_r=0)
        diag = diag_band(380, 635, CAP, 10, 275, 0)
        bot = hbar_beak_up(35, 625, 0, thick=80, beak_l=0, beak_r=165)
        return paths(top, diag, bot)
