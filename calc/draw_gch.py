#!/usr/bin/env python3
"""Генерация габаритного чертежа термошкафа на оболочке ЩМП (SVG, лист А3).

Чертёж схематичный: три проекции, габаритные и присоединительные размеры,
обозначение, основная надпись. Предназначен для согласования компоновки,
не заменяет рабочий чертёж.
"""
from __future__ import annotations

import argparse
from pathlib import Path

SHEET_W, SHEET_H = 420.0, 297.0  # А3, мм
SCALE = 5.0                      # 1:5


def dim_h(x1: float, x2: float, y: float, text: str, out: list[str], tick: float = 2.0) -> None:
    out.append(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" class="dim"/>')
    out.append(f'<path d="M{x1} {y} l4 -1.4 l0 2.8 z" class="arrow"/>')
    out.append(f'<path d="M{x2} {y} l-4 -1.4 l0 2.8 z" class="arrow"/>')
    for x in (x1, x2):
        out.append(f'<line x1="{x}" y1="{y-tick/2}" x2="{x}" y2="{y+tick/2}" class="dim"/>')
    out.append(f'<text x="{(x1+x2)/2}" y="{y-1.6}" class="dimtext">{text}</text>')


def dim_v(x: float, y1: float, y2: float, text: str, out: list[str], tick: float = 2.0) -> None:
    out.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" class="dim"/>')
    out.append(f'<path d="M{x} {y1} l-1.4 4 l2.8 0 z" class="arrow"/>')
    out.append(f'<path d="M{x} {y2} l-1.4 -4 l2.8 0 z" class="arrow"/>')
    for y in (y1, y2):
        out.append(f'<line x1="{x-tick/2}" y1="{y}" x2="{x+tick/2}" y2="{y}" class="dim"/>')
    out.append(f'<text x="{x-1.6}" y="{(y1+y2)/2}" class="dimtext" '
               f'transform="rotate(-90 {x-1.6} {(y1+y2)/2})">{text}</text>')


def build(h_mm: int, w_mm: int, d_mm: int, designation: str, name: str) -> str:
    h, w, d = h_mm / SCALE, w_mm / SCALE, d_mm / SCALE
    s: list[str] = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W}mm" height="{SHEET_H}mm" '
             f'viewBox="0 0 {SHEET_W} {SHEET_H}">')
    s.append('''<style>
      .frame{fill:none;stroke:#000;stroke-width:0.5}
      .obj{fill:#fff;stroke:#000;stroke-width:0.7}
      .thin{fill:none;stroke:#000;stroke-width:0.3}
      .dash{fill:none;stroke:#000;stroke-width:0.3;stroke-dasharray:3 1.5}
      .dim{fill:none;stroke:#000;stroke-width:0.2}
      .arrow{fill:#000;stroke:none}
      .dimtext{font:2.6px "Arial";text-anchor:middle;fill:#000}
      .note{font:2.6px "Arial";fill:#000}
      .tb{font:2.4px "Arial";fill:#000}
      .tb2{font:3.2px "Arial";fill:#000}
    </style>''')
    # рамка и основная надпись
    s.append(f'<rect x="5" y="5" width="{SHEET_W-10}" height="{SHEET_H-10}" class="frame"/>')

    # --- вид спереди ---
    fx, fy = 30.0, 30.0
    s.append(f'<rect x="{fx}" y="{fy}" width="{w}" height="{h}" class="obj"/>')
    s.append(f'<rect x="{fx+3}" y="{fy+3}" width="{w-6}" height="{h-6}" class="thin"/>')  # дверь
    for i in range(4):  # замки-защёлки
        yy = fy + h - (i + 1) * h / 5
        s.append(f'<rect x="{fx+w-4}" y="{yy}" width="4" height="3" class="thin"/>')
    # крепёжные отверстия
    for (cx, cy) in ((fx + 5, fy + 5), (fx + w - 5, fy + 5), (fx + 5, fy + h - 5), (fx + w - 5, fy + h - 5)):
        s.append(f'<circle cx="{cx}" cy="{cy}" r="1.2" class="thin"/>')
    s.append(f'<text x="{fx+w/2}" y="{fy+h+8}" class="dimtext">Вид спереди</text>')

    dim_h(fx, fx + w, fy + h + 16, f"{w_mm}", s)
    dim_v(fx - 8, fy, fy + h, f"{h_mm}", s)

    # --- вид сбоку ---
    sx = fx + w + 45
    s.append(f'<rect x="{sx}" y="{fy}" width="{d}" height="{h}" class="obj"/>')
    s.append(f'<rect x="{sx+d-3}" y="{fy+2}" width="3" height="{h-4}" class="thin"/>')  # дверь
    s.append(f'<text x="{sx+d/2}" y="{fy+h+8}" class="dimtext">Вид сбоку</text>')
    dim_h(sx, sx + d, fy + h + 16, f"{d_mm}", s)
    dim_v(sx - 8, fy, fy + h, f"{h_mm}", s)

    # --- вид снизу (вводы) ---
    ty = fy + h + 25
    s.append(f'<rect x="{fx}" y="{ty}" width="{w}" height="{d}" class="obj"/>')
    for i in range(6):  # 6 x PG-9
        cx = fx + 12 + i * 9
        s.append(f'<circle cx="{cx}" cy="{ty+d/2}" r="1.4" class="thin"/>')
    for i in range(2):  # 2 x PG-11
        cx = fx + w - 25 + i * 9
        s.append(f'<circle cx="{cx}" cy="{ty+d/2}" r="1.9" class="thin"/>')
    s.append(f'<text x="{fx+w/2}" y="{ty+d+7}" class="dimtext">Вид снизу (вводы PG-9 x6, PG-11 x2)</text>')

    # --- примечания ---
    notes = [
        "Технические требования",
        f"1. Оболочка ЩМП {w_mm}x{h_mm}x{d_mm} мм, IP65, сталь 1,5 мм.",
        "2. Теплоизоляция ППУ 20 мм по внутренним поверхностям, кроме двери.",
        "3. Обогрев: 2 x 45 Вт на DIN-рейке, термостаты YCE-TNC-00-60 (2 шт.).",
        "4. Вводы: 6 x PG-9, 2 x PG-11 (снизу).",
        "5. Размеры для справок. Масса без наполнения - см. спецификацию.",
    ]
    for i, t in enumerate(notes):
        s.append(f'<text x="30" y="{ty+d+16+i*6.0}" class="note">{t}</text>')

    # --- основная надпись ---
    tbx, tby = 240.0, 262.0
    s.append(f'<rect x="{tbx}" y="{tby}" width="{SHEET_W-5-tbx}" height="{SHEET_H-5-tby}" class="frame"/>')
    s.append(f'<line x1="{tbx}" y1="{tby+10}" x2="{SHEET_W-5}" y2="{tby+10}" class="frame"/>')
    s.append(f'<line x1="{tbx}" y1="{tby+22}" x2="{SHEET_W-5}" y2="{tby+22}" class="frame"/>')
    s.append(f'<text x="{tbx+3}" y="{tby+7}" class="tb2">{designation}</text>')
    s.append(f'<text x="{tbx+3}" y="{tby+18}" class="tb">{name}</text>')
    s.append(f'<text x="{tbx+3}" y="{tby+28}" class="tb">Габаритный чертёж</text>')
    s.append(f'<text x="{SHEET_W-40}" y="{tby+28}" class="tb">Масштаб 1:{int(SCALE)}</text>')
    s.append(f'<text x="{SHEET_W-40}" y="{tby+18}" class="tb">Лист 1</text>')
    s.append(f'<text x="{SHEET_W-40}" y="{tby+7}" class="tb">Масса -</text>')
    s.append('</svg>')
    return "\n".join(s)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--h", type=int, default=650)
    ap.add_argument("--w", type=int, default=500)
    ap.add_argument("--d", type=int, default=220)
    ap.add_argument("--designation", default="ЯИНТ.466452.016-01ГЧ")
    ap.add_argument("--name", default="Аппаратура ЛАМА-2242, исп. -50 °C (ЩМП 08)")
    ap.add_argument("--out", default="out/ГЧ-ЩМП-08.svg")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(args.h, args.w, args.d, args.designation, args.name), encoding="utf-8")
    print(f"сохранено: {out}")


if __name__ == "__main__":
    main()
