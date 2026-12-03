#!/usr/bin/env python3
"""生成作品集的分享大图（1200×630，Open Graph 规格）。

纯 PIL 绘制，不联网、不依赖任何素材；配色与 site/style.css 的变量一致：
背景 #0b0e12、卡片 #12171e、描边 #232b36、主字 #e7ebf0、暗字 #8b97a6、琥珀 #ffd166。
用法：python3 portfolio/make_og_image.py
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
BG = (11, 14, 18)
CARD = (18, 23, 30)
LINE = (35, 43, 54)
FG = (231, 235, 240)
MUTED = (139, 151, 166)
AMBER = (255, 209, 102)

FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "site" / "og.png"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def main() -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # 顶部一条琥珀细线，和站点的强调色呼应
    d.rectangle([0, 0, W, 6], fill=AMBER)

    # 卡片区
    d.rounded_rectangle([64, 84, W - 64, H - 96], radius=18, fill=CARD, outline=LINE, width=2)

    kicker = font(FONT_REG, 26)
    d.text((108, 128), "求职作品集 · 2026-12", font=kicker, fill=MUTED)
    d.text((W - 108, 128), "wanxiangapp.xyz/portfolio/", font=font(FONT_MONO, 21), fill=AMBER, anchor="ra")

    d.text((104, 176), "只收录实测可复现的", font=font(FONT_BOLD, 62), fill=FG)
    d.text((104, 252), "Agent 项目", font=font(FONT_BOLD, 62), fill=AMBER)

    body = "12 个项目，每个数字都从本机落盘的 JSON 重新读出，附复现命令。"
    body2 = "没测过的地方写成边界，而不是跳过。"
    d.text((108, 352), body, font=font(FONT_REG, 30), fill=FG)
    d.text((108, 396), body2, font=font(FONT_REG, 30), fill=MUTED)

    # 三个事实条
    facts = [("12", "项目"), ("0", "CDN 依赖"), ("26", "条验收断言")]
    x = 108
    for num, label in facts:
        d.rounded_rectangle([x, 448, x + 214, 516], radius=10, fill=(13, 18, 24), outline=LINE, width=1)
        d.text((x + 18, 466), num, font=font(FONT_MONO, 32), fill=AMBER)
        d.text((x + 86, 476), label, font=font(FONT_REG, 21), fill=MUTED)
        x += 238

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print(f"{OUT}  {OUT.stat().st_size} bytes  {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
