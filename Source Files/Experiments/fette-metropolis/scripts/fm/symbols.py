"""Figures 0-9 and punctuation/symbols for Fette Metropolis."""
from __future__ import annotations

import math

from .primitives import (
    CAP, CURVE_CAP, DESC, FL_CAP, K, OVS, SH_CAP, SW_CAP, THIN_CAP, XH,
    Path, arcband, circle, diag_band, hbar_beak_down, hbar_beak_up, holes,
    oval, paths, poly, quad_from_line, rect, wedge_vstem,
)


def _comma_drop(cx, cy, r=66, tail_dx=-75, tail_dy=-185):
    """Curved Antiqua comma/quote drop (ball + sweeping tapered tail)."""
    dot = circle(cx, cy, r)
    tail = (
        Path()
        .move(cx + r * 0.85, cy - r * 0.15)
        .curve(cx + r * 0.95, cy - r * 1.15, cx + tail_dx * 0.35, cy + tail_dy * 0.85, cx + tail_dx, cy + tail_dy)
        .line(cx + tail_dx - 22, cy + tail_dy + 34)
        .curve(cx + tail_dx * 0.2, cy + tail_dy * 0.55, cx + r * 0.2, cy - r * 0.7, cx - r * 0.1, cy - r * 0.6)
        .close()
    )
    return [dot, tail]


def _quote_open(cx, cy, r=56):
    """Opening quote curl (6-shape: ball at bottom, tail sweeping up-right)."""
    dot = circle(cx, cy, r)
    tail = (
        Path()
        .move(cx - r * 0.85, cy + r * 0.15)
        .curve(cx - r * 0.95, cy + r * 1.15, cx + 25, cy + 135, cx + 65, cy + 160)
        .line(cx + 82, cy + 132)
        .curve(cx + 28, cy + 95, cx - r * 0.15, cy + r * 0.7, cx + r * 0.1, cy + r * 0.6)
        .close()
    )
    return [dot, tail]


def _quote_close(cx, cy, r=56):
    """Closing quote curl (9-shape: ball at top, tail sweeping down-left)."""
    return _comma_drop(cx, cy, r=r, tail_dx=-65, tail_dy=-160)


def build_symbols(register):
    # --- Figures 0-9 --------------------------------------------------------
    @register("zero", 670)
    def g_zero():
        outer = oval(335, CAP / 2.0, 300, CAP / 2.0 + OVS)
        inner = oval(335, CAP / 2.0, 300 - 196, CAP / 2.0 + OVS - CURVE_CAP)
        return paths(outer), holes(inner)

    @register("one", 480)
    def g_one():
        stem = wedge_vstem(165, 0, CAP, sw=SW_CAP, tl=False, tr=False, bl=True, br=True, fl=74, sh=60)
        flag = (
            Path()
            .move(165, CAP)
            .line(210, CAP)
            .line(210, 535)
            .line(35, 535)
            .line(35, 578)
            .curve(92, 592, 138, 634, 165, CAP)
            .close()
        )
        return paths(stem, flag)

    @register("two", 600)
    def g_two():
        # High-contrast arch + sweeping diagonal from top-right to bottom-left + beaked base
        y1 = CAP + OVS
        arch = (
            Path()
            .move(40, 520)
            .curve(40, 650, 145, y1, 295, y1)
            .curve(455, y1, 560, 645, 560, 515)
            .curve(560, 405, 485, 325, 345, 225)
            .curve(245, 155, 195, 110, 175, 65)
            .line(40, 65)
            .line(40, 95)
            .curve(85, 160, 165, 230, 250, 305)
            .curve(355, 398, 392, 455, 392, 525)
            .curve(392, 618, 355, y1 - CURVE_CAP, 285, y1 - CURVE_CAP)
            .curve(220, y1 - CURVE_CAP, 180, 610, 180, 520)
            .close()
        )
        ball = circle(112, 525, 72)
        base = hbar_beak_up(40, 565, 0, thick=90, beak_l=0, beak_r=155, tip=16)
        return paths(arch, ball, base)

    @register("three", 600)
    def g_three():
        y1, y0 = CAP + OVS, -OVS
        body = (
            Path()
            .move(55, 565)
            .curve(55, 670, 155, y1, 295, y1)
            .curve(455, y1, 545, 655, 545, 545)
            .curve(545, 452, 480, 395, 395, 378)
            .curve(505, 355, 575, 285, 575, 182)
            .curve(575, 52, 465, y0, 290, y0)
            .curve(135, y0, 35, 58, 35, 168)
            .line(165, 168)
            .curve(165, 88, 212, y0 + CURVE_CAP, 282, y0 + CURVE_CAP)
            .curve(355, y0 + CURVE_CAP, 395, 95, 395, 188)
            .curve(395, 290, 345, 355, 230, 355)
            .line(195, 355)
            .line(195, 405)
            .line(235, 405)
            .curve(335, 405, 375, 462, 375, 548)
            .curve(375, 632, 338, y1 - CURVE_CAP, 278, y1 - CURVE_CAP)
            .curve(215, y1 - CURVE_CAP, 180, 628, 180, 565)
            .close()
        )
        b_top = circle(118, 565, 66)
        b_bot = circle(105, 168, 72)
        return paths(body, b_top, b_bot)

    @register("four", 620)
    def g_four():
        # Heavy right stem, proper top-right -> bottom-left diagonal, crisp horizontal bar
        stem = wedge_vstem(365, 0, CAP, sw=SW_CAP - 10, tl=False, tr=False, bl=True, br=True, fl=55, sh=52)
        diag = diag_band(365, 435, CAP, 30, 100, 210)
        bar = rect(30, 200, 595, 255)
        return paths(stem, diag, bar)

    @register("five", 615)
    def g_five():
        # Seamless top bar + stem + bold RIGHT-curving lower bowl
        top = hbar_beak_down(75, 545, CAP, thick=88, beak_l=0, beak_r=124, tip=16)
        stem = rect(75, 345, 138, CAP)
        y0 = -OVS
        bowl = (
            Path()
            .move(75, 345)
            .curve(135, 412, 220, 458, 320, 458)
            .curve(485, 458, 588, 360, 588, 215)
            .curve(588, 62, 475, y0, 290, y0)
            .curve(138, y0, 35, 58, 35, 170)
            .line(170, 170)
            .curve(170, 88, 218, y0 + CURVE_CAP, 290, y0 + CURVE_CAP)
            .curve(368, y0 + CURVE_CAP, 405, 108, 405, 218)
            .curve(405, 338, 360, 405, 280, 405)
            .curve(208, 405, 152, 378, 128, 340)
            .line(75, 340)
            .close()
        )
        ball = circle(108, 170, 74)
        return paths(top, stem, bowl, ball)

    @register("six", 640)
    def g_six():
        y0, y1 = -OVS, CAP + OVS
        outer = (
            Path()
            .move(545, 595)
            .curve(535, 682, 458, y1, 358, y1)
            .curve(170, y1, 35, 565, 35, 315)
            .curve(35, 92, 152, y0, 325, y0)
            .curve(498, y0, 605, 92, 605, 238)
            .curve(605, 375, 502, 462, 358, 462)
            .curve(282, 462, 238, 440, 212, 408)
            .curve(218, 575, 275, y1 - CURVE_CAP, 358, y1 - CURVE_CAP)
            .curve(410, y1 - CURVE_CAP, 435, 645, 435, 595)
            .close()
        )
        ball = circle(492, 595, 72)
        hole = oval(325, 226, 118, 186)
        return paths(outer, ball), holes(hole)

    @register("seven", 610)
    def g_seven():
        top = hbar_beak_down(35, 580, CAP, thick=84, beak_l=144, beak_r=0, tip=16)
        diag = diag_band(420, 580, CAP, 130, 330, 0)
        return paths(top, diag)

    @register("eight", 640)
    def g_eight():
        y0, y1 = -OVS, CAP + OVS
        top_o = oval(320, 550, 255, y1 - 550)
        bot_o = oval(320, 195, 288, 195 - y0)
        top_h = oval(320, 550, 96, (y1 - 550) - 54)
        bot_h = oval(320, 195, 110, (195 - y0) - 56)
        return paths(top_o, bot_o), holes(top_h, bot_h)

    @register("nine", 640)
    def g_nine():
        fills, hls = g_six()
        f2 = [p.transformed(-1, 0, 0, -1, 640, CAP) for p in fills]
        h2 = [p.transformed(-1, 0, 0, -1, 640, CAP) for p in hls]
        return paths(f2), holes(h2)

    # --- Punctuation & Symbols ----------------------------------------------
    @register("period", 240)
    def g_period():
        return paths(circle(120, 74, 74))

    @register("comma", 250)
    def g_comma():
        return paths(*_comma_drop(130, 82, r=68, tail_dx=-82, tail_dy=-195))

    @register("colon", 240)
    def g_colon():
        return paths(circle(120, 415, 72), circle(120, 74, 72))

    @register("semicolon", 250)
    def g_semicolon():
        return paths(circle(130, 415, 70), *_comma_drop(130, 82, r=68, tail_dx=-82, tail_dy=-195))

    @register("exclam", 290)
    def g_exclam():
        stem = (
            Path()
            .move(75, CAP)
            .line(225, CAP)
            .line(185, 210)
            .line(115, 210)
            .close()
        )
        dot = circle(150, 74, 74)
        return paths(stem, dot)

    @register("question", 510)
    def g_question():
        y1 = CAP + OVS
        hook = (
            Path()
            .move(40, 555)
            .curve(40, 665, 138, y1, 265, y1)
            .curve(405, y1, 485, 652, 485, 535)
            .curve(485, 425, 418, 365, 345, 315)
            .curve(295, 282, 275, 250, 275, 210)
            .line(205, 210)
            .curve(205, 278, 228, 330, 278, 385)
            .curve(318, 430, 332, 478, 332, 542)
            .curve(332, 628, 300, y1 - CURVE_CAP, 245, y1 - CURVE_CAP)
            .curve(192, y1 - CURVE_CAP, 165, 625, 165, 555)
            .close()
        )
        ball = circle(105, 555, 66)
        dot = circle(240, 74, 74)
        return paths(hook, ball, dot)

    @register("quotesingle", 220)
    def g_quotesingle():
        return paths(poly((65, 720), (155, 720), (132, 495), (88, 495)))

    @register("quotedbl", 390)
    def g_quotedbl():
        a = poly((45, 720), (135, 720), (112, 495), (68, 495))
        b = poly((235, 720), (325, 720), (302, 495), (258, 495))
        return paths(a, b)

    @register("quoteleft", 240)
    def g_quoteleft():
        return paths(*_quote_open(110, 560))

    @register("quoteright", 240)
    def g_quoteright():
        return paths(*_quote_close(130, 655))

    @register("quotedblleft", 420)
    def g_quotedblleft():
        return paths(*_quote_open(95, 560), *_quote_open(255, 560))

    @register("quotedblright", 420)
    def g_quotedblright():
        return paths(*_quote_close(120, 655), *_quote_close(280, 655))

    @register("quotesinglbase", 240)
    def g_quotesinglbase():
        return paths(*_comma_drop(130, 82, r=60, tail_dx=-68, tail_dy=-165))

    @register("quotedblbase", 420)
    def g_quotedblbase():
        return paths(
            *_comma_drop(120, 82, r=60, tail_dx=-68, tail_dy=-165),
            *_comma_drop(280, 82, r=60, tail_dx=-68, tail_dy=-165),
        )

    @register("hyphen", 340)
    def g_hyphen():
        return paths(rect(40, 225, 295, 310))

    @register("endash", 520)
    def g_endash():
        return paths(rect(40, 230, 480, 305))

    @register("emdash", 840)
    def g_emdash():
        return paths(rect(40, 230, 800, 305))

    @register("periodcentered", 320)
    def g_periodcentered():
        # Bold centered dot like D · Stempel · Aktien-Ges. in company.png
        return paths(circle(160, 290, 96))

    def _paren(flip):
        band = arcband(290, 310, 235, 450, 125, 395, 108, 252)
        if flip:
            band = band.transformed(-1, 0, 0, 1, 580, 0)
        return paths(band)

    @register("parenleft", 360)
    def g_parenleft():
        return _paren(False)

    @register("parenright", 360)
    def g_parenright():
        return _paren(True)

    def _bracket(flip):
        parts = [rect(80, -130, 185, 740), rect(80, 682, 310, 740), rect(80, -130, 310, -72)]
        if flip:
            parts = [p.transformed(-1, 0, 0, 1, 390, 0) for p in parts]
        return paths(*parts)

    @register("bracketleft", 360)
    def g_bracketleft():
        return _bracket(False)

    @register("bracketright", 360)
    def g_bracketright():
        return _bracket(True)

    @register("slash", 420)
    def g_slash():
        return paths(diag_band(275, 365, 740, 45, 135, -120))

    @register("asterisk", 460)
    def g_asterisk():
        cx, cy, r = 230, 560, 145
        bars = []
        for ang in (90, 210, 330):
            dx, dy = r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))
            bars.append(quad_from_line((cx - dx, cy - dy), (cx + dx, cy + dy), 76, 76))
        return paths(*bars)

    @register("ampersand", 700)
    def g_ampersand():
        # Classic Antiqua ampersand: upper loop + lower bowl + crossing diagonal + right arm
        up_o = oval(255, 565, 165, 165)
        up_h = oval(255, 565, 68, 112)
        lo_o = oval(265, 200, 225, 214)
        lo_h = oval(265, 200, 100, 152)
        diag = diag_band(115, 275, 540, 445, 625, 0)
        arm = diag_band(540, 608, 390, 365, 435, 35)
        arm_ser = hbar_beak_down(455, 650, 390, thick=46, beak_l=0, beak_r=0)
        foot = rect(430, 0, 655, 48)
        return paths(up_o, lo_o, diag, arm, arm_ser, foot), holes(up_h, lo_h)

    @register("at", 720)
    def g_at():
        ring = arcband(350, 310, 310, 320, 235, 258, 325, 35)
        a_o = oval(340, 310, 155, 155)
        a_h = oval(340, 310, 62, 95)
        a_stem = rect(425, 155, 505, 465)
        return paths(ring, a_o, a_stem), holes(a_h)

    @register("numbersign", 580)
    def g_numbersign():
        v1 = diag_band(165, 250, 700, 95, 180, 0)
        v2 = diag_band(390, 475, 700, 320, 405, 0)
        h1 = rect(35, 195, 535, 265)
        h2 = rect(55, 435, 555, 505)
        return paths(v1, v2, h1, h2)

    @register("percent", 720)
    def g_percent():
        c1 = oval(165, 555, 125, 165)
        h1 = oval(165, 555, 50, 110)
        c2 = oval(545, 165, 125, 165)
        h2 = oval(545, 165, 50, 110)
        bar = diag_band(510, 580, 720, 140, 210, 0)
        return paths(c1, c2, bar), holes(h1, h2)

    @register("plus", 520)
    def g_plus():
        return paths(rect(60, 290, 460, 360), rect(225, 125, 295, 525))

    @register("equal", 520)
    def g_equal():
        return paths(rect(60, 365, 460, 435), rect(60, 185, 460, 255))

    def _less(flip):
        a = quad_from_line((415, 575), (85, 325), 76, 76)
        b = quad_from_line((85, 325), (415, 75), 76, 76)
        if flip:
            a = a.transformed(-1, 0, 0, 1, 500, 0)
            b = b.transformed(-1, 0, 0, 1, 500, 0)
        return paths(a, b)

    @register("less", 500)
    def g_less():
        return _less(False)

    @register("greater", 500)
    def g_greater():
        return _less(True)
