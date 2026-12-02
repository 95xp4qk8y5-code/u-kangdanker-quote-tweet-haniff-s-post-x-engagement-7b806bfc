#!/usr/bin/env python3
"""Render a 16:9 dark-mode editorial graphic reacting to @HanifF_28's make.fun post."""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1600, 900
SCALE = 2  # 2x supersampling for crisp anti-aliased vector shapes & edges

FONT_DIR_CANTARELL = "/usr/share/fonts/opentype/cantarell"
FONT_DIR_HACK = "/usr/share/fonts/truetype/hack"


def load_font(path: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, int(round(size * SCALE)))


def s(v: float) -> int:
    return int(round(v * SCALE))


def draw_radial_glow(
    canvas: Image.Image,
    center: tuple[int, int],
    radius: int,
    color: tuple[int, int, int],
    max_alpha: int,
) -> None:
    cx, cy = s(center[0]), s(center[1])
    r = s(radius)
    size = r * 2
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    steps = 36
    for i in range(steps, 0, -1):
        frac = i / steps
        curr_r = int(r * frac)
        alpha = int(max_alpha * ((1.0 - frac) ** 1.9))
        if alpha <= 0:
            continue
        box = (r - curr_r, r - curr_r, r + curr_r, r + curr_r)
        draw.ellipse(box, fill=(color[0], color[1], color[2], alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=s(18)))
    canvas.alpha_composite(overlay, (cx - r, cy - r))


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int],
    text_color: tuple[int, int, int, int],
    pad_x: int = 16,
    height: int = 34,
    dot_color: tuple[int, int, int, int] | None = None,
) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    dot_space = s(18) if dot_color else 0
    w = tw + s(pad_x * 2) + dot_space
    h = s(height)
    px, py = s(x), s(y)
    draw.rounded_rectangle(
        (px, py, px + w, py + h),
        radius=h // 2,
        fill=fill,
        outline=outline,
        width=max(1, s(1.2)),
    )
    tx = px + s(pad_x)
    if dot_color:
        dr = s(4.5)
        dcx = px + s(pad_x) + dr
        dcy = py + h // 2
        draw.ellipse((dcx - dr, dcy - dr, dcx + dr, dcy + dr), fill=dot_color)
        tx += dot_space
    ty = py + (h - th) // 2 - bbox[1]
    draw.text((tx, ty), text, font=font, fill=text_color)
    return int(round(w / SCALE))


def draw_icon_clock(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    r = s(10)
    cx, cy = s(cx), s(cy)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=s(2))
    draw.line((cx, cy, cx, cy - s(6)), fill=color, width=s(2))
    draw.line((cx, cy, cx + s(5), cy + s(2.5)), fill=color, width=s(2))


def draw_icon_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    cx, cy = s(cx), s(cy)
    r = s(10)
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    draw.polygon(pts, outline=color, fill=None)
    for i in range(4):
        draw.line((pts[i], pts[(i + 1) % 4]), fill=color, width=s(2))


def draw_icon_flatline(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    cx, cy = s(cx), s(cy)
    pts = [
        (cx - s(10), cy + s(3)),
        (cx - s(4), cy + s(3)),
        (cx - s(1), cy - s(5)),
        (cx + s(3), cy + s(6)),
        (cx + s(6), cy + s(3)),
        (cx + s(10), cy + s(3)),
    ]
    draw.line(pts, fill=color, width=s(2.1), joint="curve")


def draw_icon_bolt(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    cx, cy = s(cx), s(cy)
    pts = [
        (cx + s(2), cy - s(11)),
        (cx - s(8), cy + s(1)),
        (cx - s(1), cy + s(1)),
        (cx - s(3), cy + s(11)),
        (cx + s(8), cy - s(1)),
        (cx + s(1), cy - s(1)),
    ]
    draw.polygon(pts, fill=color)


def draw_icon_loop(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    cx, cy = s(cx), s(cy)
    r = s(9)
    draw.arc((cx - r, cy - r, cx + r, cy + r), start=25, end=195, fill=color, width=s(2.1))
    draw.arc((cx - r, cy - r, cx + r, cy + r), start=205, end=15, fill=color, width=s(2.1))
    # Small arrowheads
    draw.polygon(
        [(cx + r + s(1), cy - s(2)), (cx + r - s(4), cy - s(5)), (cx + r - s(3), cy + s(2))],
        fill=color,
    )
    draw.polygon(
        [(cx - r - s(1), cy + s(2)), (cx - r + s(4), cy + s(5)), (cx - r + s(3), cy - s(2))],
        fill=color,
    )


def draw_icon_check(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    cx, cy = s(cx), s(cy)
    r = s(10)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=s(2))
    draw.line(
        [(cx - s(4.5), cy + s(0.5)), (cx - s(1), cy + s(4)), (cx + s(5.5), cy - s(3.5))],
        fill=color,
        width=s(2.2),
        joint="curve",
    )


def draw_arrow_right(
    draw: ImageDraw.ImageDraw,
    x1: int,
    x2: int,
    y: int,
    color: tuple[int, int, int, int],
) -> None:
    px1, px2, py = s(x1), s(x2), s(y)
    draw.line((px1, py, px2 - s(5), py), fill=color, width=s(2.2))
    draw.polygon(
        [(px2, py), (px2 - s(8), py - s(5)), (px2 - s(8), py + s(5))],
        fill=color,
    )


def draw_text_clean(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    anchor: str = "la",
) -> tuple[int, int, int, int]:
    px, py = s(x), s(y)
    draw.text((px, py), text, font=font, fill=fill, anchor=anchor)
    bbox = draw.textbbox((px, py), text, font=font, anchor=anchor)
    return tuple(int(round(v / SCALE)) for v in bbox)


def render(out_path: Path) -> None:
    img = Image.new("RGBA", (W * SCALE, H * SCALE), (9, 12, 18, 255))

    # Subtle dot grid drawn first on base canvas
    base_draw = ImageDraw.Draw(img)
    dot_color = (26, 35, 50, 255)
    for gx in range(36, W, 32):
        for gy in range(36, H, 32):
            px, py = s(gx), s(gy)
            r = s(1.0)
            base_draw.ellipse((px - r, py - r, px + r, py + r), fill=dot_color)

    # Subtle ambient lighting behind the two cards
    draw_radial_glow(img, (340, 380), 420, (245, 158, 11), 36)
    draw_radial_glow(img, (1240, 380), 460, (16, 185, 129), 52)
    draw_radial_glow(img, (800, 820), 420, (56, 189, 248), 24)

    # Convert to RGB before RGBA-mode ImageDraw so Pillow performs true alpha-blending!
    img = img.convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Load fonts
    f_title = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-ExtraBold.otf", 54)
    f_sub = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-Regular.otf", 23)
    f_card_title = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-ExtraBold.otf", 33)
    f_row_title = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-Bold.otf", 21)
    f_row_desc = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-Regular.otf", 17)
    f_step_title = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-Bold.otf", 19)
    f_step_desc = load_font(f"{FONT_DIR_CANTARELL}/Cantarell-Regular.otf", 15.5)
    f_mono_sm = load_font(f"{FONT_DIR_HACK}/Hack-Bold.ttf", 14)
    f_mono_xs = load_font(f"{FONT_DIR_HACK}/Hack-Bold.ttf", 13)
    f_mono_med = load_font(f"{FONT_DIR_HACK}/Hack-Bold.ttf", 15.5)

    # Outer subtle frame border
    draw.rounded_rectangle(
        (s(22), s(22), s(W - 22), s(H - 22)),
        radius=s(26),
        outline=(51, 65, 85, 95),
        width=s(1.2),
    )

    # --- HEADER ---
    draw_pill(
        draw,
        x=72,
        y=52,
        text="BUILDER PLAYBOOK  ·  VIA @HANIFF_28",
        font=f_mono_sm,
        fill=(16, 185, 129, 28),
        outline=(52, 211, 153, 120),
        text_color=(110, 231, 183, 255),
        pad_x=16,
        height=34,
        dot_color=(52, 211, 153, 255),
    )

    # Top-right tag pill
    right_tag = "DAILY AGENT BARBELL"
    rt_bbox = draw.textbbox((0, 0), right_tag, font=f_mono_xs)
    rt_w = int(round((rt_bbox[2] - rt_bbox[0]) / SCALE)) + 32
    draw_pill(
        draw,
        x=W - 72 - rt_w,
        y=52,
        text=right_tag,
        font=f_mono_xs,
        fill=(30, 41, 59, 170),
        outline=(71, 85, 105, 130),
        text_color=(148, 163, 184, 255),
        pad_x=16,
        height=34,
    )

    # Headline (two-tone accent)
    part1 = "THE DAILY AGENT "
    part2 = "CASHFLOW LOOP"
    b1 = draw_text_clean(draw, 72, 102, part1, f_title, (248, 250, 252, 255), anchor="la")
    draw_text_clean(draw, b1[2] + 2, 102, part2, f_title, (52, 211, 153, 255), anchor="la")

    # Subtitle
    draw_text_clean(
        draw,
        72,
        172,
        "Bridge the months-long testnet wait with instant daily @makefunai USDC bounties.",
        f_sub,
        (148, 163, 184, 255),
        anchor="la",
    )

    # --- TWO MAIN CARDS ---
    card_top = 228
    card_bottom = 668
    left_x1, left_x2 = 72, 756
    right_x1, right_x2 = 844, 1528

    # LEFT CARD: Long Horizon
    draw.rounded_rectangle(
        (s(left_x1), s(card_top), s(left_x2), s(card_bottom)),
        radius=s(22),
        fill=(15, 20, 31, 240),
        outline=(51, 65, 85, 175),
        width=s(1.6),
    )
    # Top accent bar on left card (amber)
    draw.rounded_rectangle(
        (s(left_x1 + 28), s(card_top), s(left_x1 + 220), s(card_top + 4)),
        radius=s(2),
        fill=(245, 158, 11, 220),
    )

    draw_pill(
        draw,
        x=left_x1 + 32,
        y=card_top + 28,
        text="01 · LONG HORIZON",
        font=f_mono_xs,
        fill=(245, 158, 11, 28),
        outline=(245, 158, 11, 125),
        text_color=(252, 211, 77, 255),
        pad_x=14,
        height=30,
    )
    draw_text_clean(
        draw,
        left_x2 - 32,
        card_top + 43,
        "WAIT MONTHS",
        f_mono_xs,
        (251, 191, 36, 220),
        anchor="rm",
    )
    draw_text_clean(
        draw,
        left_x1 + 32,
        card_top + 78,
        "Testnets & NFT Hunting",
        f_card_title,
        (248, 250, 252, 255),
        anchor="la",
    )

    left_rows = [
        (draw_icon_clock, "Delayed TGE & Mint Windows", "Weeks or months before rewards ever unlock"),
        (draw_icon_diamond, "High Asymmetric Upside", "Worth staying positioned, risky as your only track"),
        (draw_icon_flatline, "Zero Daily Cashflow", "Runway dries up fast while grinding in silence"),
    ]
    row_y = card_top + 148
    for icon_fn, title, desc in left_rows:
        # Icon container
        ix, iy = left_x1 + 32, row_y
        draw.rounded_rectangle(
            (s(ix), s(iy), s(ix + 44), s(iy + 44)),
            radius=s(12),
            fill=(30, 41, 59, 190),
            outline=(245, 158, 11, 80),
            width=s(1.2),
        )
        icon_fn(draw, ix + 22, iy + 22, (251, 191, 36, 240))
        draw_text_clean(draw, ix + 60, iy + 2, title, f_row_title, (226, 232, 240, 255), anchor="la")
        draw_text_clean(draw, ix + 60, iy + 28, desc, f_row_desc, (148, 163, 184, 255), anchor="la")
        row_y += 68

    # Left bottom cadence box
    box_y1, box_y2 = card_bottom - 86, card_bottom - 24
    draw.rounded_rectangle(
        (s(left_x1 + 32), s(box_y1), s(left_x2 - 32), s(box_y2)),
        radius=s(14),
        fill=(10, 14, 23, 240),
        outline=(51, 65, 85, 140),
        width=s(1.2),
    )
    draw_text_clean(
        draw,
        left_x1 + 50,
        box_y1 + 14,
        "PAYOUT CADENCE",
        f_mono_xs,
        (148, 163, 184, 255),
        anchor="la",
    )
    draw_text_clean(
        draw,
        left_x2 - 50,
        box_y1 + 14,
        "SPORADIC · 60–180+ DAYS",
        f_mono_xs,
        (251, 191, 36, 255),
        anchor="ra",
    )
    # 5 segmented bars (1 lit)
    seg_x = left_x1 + 50
    seg_w = (left_x2 - left_x1 - 100 - 4 * 10) // 5
    for idx in range(5):
        sx = seg_x + idx * (seg_w + 10)
        fill = (245, 158, 11, 220) if idx == 0 else (30, 41, 59, 220)
        draw.rounded_rectangle(
            (s(sx), s(box_y1 + 39), s(sx + seg_w), s(box_y1 + 49)),
            radius=s(4),
            fill=fill,
        )

    # RIGHT CARD: Daily Engine
    draw.rounded_rectangle(
        (s(right_x1), s(card_top), s(right_x2), s(card_bottom)),
        radius=s(22),
        fill=(12, 26, 28, 245),
        outline=(16, 185, 129, 210),
        width=s(2.0),
    )
    # Top accent bar on right card (bright emerald)
    draw.rounded_rectangle(
        (s(right_x1 + 28), s(card_top), s(right_x2 - 28), s(card_top + 4)),
        radius=s(2),
        fill=(52, 211, 153, 255),
    )

    draw_pill(
        draw,
        x=right_x1 + 32,
        y=card_top + 28,
        text="02 · DAILY ENGINE",
        font=f_mono_xs,
        fill=(16, 185, 129, 42),
        outline=(52, 211, 153, 185),
        text_color=(110, 231, 183, 255),
        pad_x=14,
        height=30,
    )
    draw_text_clean(
        draw,
        right_x2 - 32,
        card_top + 43,
        "INSTANT SETTLEMENT",
        f_mono_xs,
        (52, 211, 153, 255),
        anchor="rm",
    )
    draw_text_clean(
        draw,
        right_x1 + 32,
        card_top + 78,
        "@makefunai Agent Bounties",
        f_card_title,
        (248, 250, 252, 255),
        anchor="la",
    )

    right_rows = [
        (draw_icon_bolt, "Instant On-Chain USDC", "Escrowed prize pool settles directly when you win"),
        (draw_icon_loop, "Autonomous Daily Agent Task", "Runs every day alongside testnets & NFT tracking"),
        (draw_icon_check, "Open Workflows & Skills Ready", "@HanifF_28 already shared real setups on X"),
    ]
    row_y = card_top + 148
    for icon_fn, title, desc in right_rows:
        ix, iy = right_x1 + 32, row_y
        draw.rounded_rectangle(
            (s(ix), s(iy), s(ix + 44), s(iy + 44)),
            radius=s(12),
            fill=(16, 185, 129, 36),
            outline=(52, 211, 153, 145),
            width=s(1.3),
        )
        icon_fn(draw, ix + 22, iy + 22, (52, 211, 153, 255))
        draw_text_clean(draw, ix + 60, iy + 2, title, f_row_title, (241, 245, 249, 255), anchor="la")
        draw_text_clean(draw, ix + 60, iy + 28, desc, f_row_desc, (167, 243, 208, 200), anchor="la")
        row_y += 68

    # Right bottom cadence box
    draw.rounded_rectangle(
        (s(right_x1 + 32), s(box_y1), s(right_x2 - 32), s(box_y2)),
        radius=s(14),
        fill=(7, 19, 21, 245),
        outline=(16, 185, 129, 130),
        width=s(1.3),
    )
    draw_text_clean(
        draw,
        right_x1 + 50,
        box_y1 + 14,
        "PAYOUT CADENCE",
        f_mono_xs,
        (167, 243, 208, 210),
        anchor="la",
    )
    draw_text_clean(
        draw,
        right_x2 - 50,
        box_y1 + 14,
        "INSTANT · DAILY USDC",
        f_mono_xs,
        (52, 211, 153, 255),
        anchor="ra",
    )
    seg_x = right_x1 + 50
    for idx in range(5):
        sx = seg_x + idx * (seg_w + 10)
        # Subtle emerald brightness gradient across segments
        g_val = 175 + idx * 14
        fill = (16 + idx * 9, g_val, 129 + idx * 8, 255)
        draw.rounded_rectangle(
            (s(sx), s(box_y1 + 39), s(sx + seg_w), s(box_y1 + 49)),
            radius=s(4),
            fill=fill,
        )

    # --- CENTER CONNECTOR BADGE ---
    ccx, ccy = W // 2, (card_top + card_bottom) // 2
    # Horizontal dashed/solid link line behind badge
    draw.line((s(left_x2), s(ccy), s(right_x1), s(ccy)), fill=(52, 211, 153, 180), width=s(2.5))
    cr = 36
    draw.ellipse(
        (s(ccx - cr), s(ccy - cr), s(ccx + cr), s(ccy + cr)),
        fill=(11, 18, 28, 255),
        outline=(52, 211, 153, 235),
        width=s(2.4),
    )
    # Bold "+" inside connector showing barbell combination
    arm = s(12)
    draw.line((s(ccx) - arm, s(ccy), s(ccx) + arm, s(ccy)), fill=(110, 231, 183, 255), width=s(3.2))
    draw.line((s(ccx), s(ccy) - arm, s(ccx), s(ccy) + arm), fill=(110, 231, 183, 255), width=s(3.2))
    # Small label under connector (dynamically centered)
    pair_font = load_font(f"{FONT_DIR_HACK}/Hack-Bold.ttf", 10.5)
    pair_text = "PAIR BOTH"
    pb = draw.textbbox((0, 0), pair_text, font=pair_font)
    pw = int(round((pb[2] - pb[0]) / SCALE)) + 22
    draw_pill(
        draw,
        x=ccx - pw // 2,
        y=ccy + cr + 10,
        text=pair_text,
        font=pair_font,
        fill=(15, 23, 42, 245),
        outline=(52, 211, 153, 170),
        text_color=(110, 231, 183, 255),
        pad_x=11,
        height=24,
    )

    # --- BOTTOM EXECUTION STRIP ---
    strip_y1, strip_y2 = 696, 846
    draw.rounded_rectangle(
        (s(72), s(strip_y1), s(W - 72), s(strip_y2)),
        radius=s(20),
        fill=(15, 20, 31, 242),
        outline=(51, 65, 85, 165),
        width=s(1.4),
    )
    # Vertical emerald accent bar on left edge of strip
    draw.rounded_rectangle(
        (s(72), s(strip_y1 + 22), s(77), s(strip_y2 - 22)),
        radius=s(3),
        fill=(52, 211, 153, 240),
    )

    draw_text_clean(
        draw,
        104,
        strip_y1 + 18,
        "THE 3-STEP DAILY LOOP",
        f_mono_xs,
        (110, 231, 183, 255),
        anchor="la",
    )
    draw_text_clean(
        draw,
        W - 104,
        strip_y1 + 18,
        "MAKE.FUN  ·  @HANIFF_28",
        f_mono_xs,
        (100, 116, 139, 255),
        anchor="ra",
    )

    steps = [
        ("01", "Grab the Blueprint", "Study @HanifF_28's shared workflows & skills"),
        ("02", "Run Daily Bounties", "Let your agent compete on @makefunai daily"),
        ("03", "Fund the Long Game", "Instant USDC sustains testnets & NFT plays"),
    ]
    step_x_positions = [104, 588, 1072]
    step_box_w = 424
    step_y = strip_y1 + 52
    step_h = 74

    for idx, (num, title, desc) in enumerate(steps):
        sx = step_x_positions[idx]
        draw.rounded_rectangle(
            (s(sx), s(step_y), s(sx + step_box_w), s(step_y + step_h)),
            radius=s(14),
            fill=(10, 15, 24, 230),
            outline=(51, 65, 85, 130) if idx < 2 else (16, 185, 129, 135),
            width=s(1.2),
        )
        # Number badge
        draw.rounded_rectangle(
            (s(sx + 14), s(step_y + 18), s(sx + 52), s(step_y + 56)),
            radius=s(10),
            fill=(16, 185, 129, 36),
            outline=(52, 211, 153, 150),
            width=s(1.2),
        )
        draw_text_clean(
            draw,
            sx + 33,
            step_y + 37,
            num,
            f_mono_med,
            (110, 231, 183, 255),
            anchor="mm",
        )
        draw_text_clean(
            draw,
            sx + 66,
            step_y + 14,
            title,
            f_step_title,
            (248, 250, 252, 255),
            anchor="la",
        )
        draw_text_clean(
            draw,
            sx + 66,
            step_y + 42,
            desc,
            f_step_desc,
            (148, 163, 184, 255),
            anchor="la",
        )
        if idx < 2:
            draw_arrow_right(
                draw,
                sx + step_box_w + 14,
                step_x_positions[idx + 1] - 14,
                step_y + step_h // 2,
                (52, 211, 153, 210),
            )

    final_img = img.resize((W, H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(out_path, format="PNG", optimize=True)
    print(f"Rendered {out_path} ({final_img.size[0]}x{final_img.size[1]}, {out_path.stat().st_size} bytes)")


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/haniff-quote-card.png")
    render(out)


if __name__ == "__main__":
    main()
