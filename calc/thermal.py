#!/usr/bin/env python3
"""Теплотехнический расчёт термошкафа (оболочка ЩМП по ТЗ).

Модель: стационарный тепловой баланс
    P_обогр + Q_внутр = U * A * (T_внутр - T_нар) * k
где
    U  - приведённый коэффициент теплопередачи ограждения, Вт/(м2*К);
    A  - площадь теплообменной поверхности, м2;
    k  - коэффициент запаса на тепловые мосты (крепёж, вводы, уплотнитель двери).

R ограждения считается по ISO 6946 / СП 50.13330:
    R = R_si + d_ст/λ_ст + d_из/λ_из + R_se
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

R_SI = 0.13      # внутренняя поверхностная плёнка, м2*К/Вт
R_SE = 0.04      # наружная поверхностная плёнка (зима), м2*К/Вт
D_STEEL = 0.0015  # сталь 1,5 мм
L_STEEL = 58.0    # λ стали, Вт/(м*К)


@dataclass(frozen=True)
class Enclosure:
    name: str
    h: float  # высота, м
    w: float  # ширина, м
    d: float  # глубина, м
    ip: str

    @property
    def area(self) -> float:
        return 2 * (self.h * self.w + self.h * self.d + self.w * self.d)

    @property
    def volume(self) -> float:
        return self.h * self.w * self.d


# Типоразмеры ЩМП из ТЗ «Типоразмеры и габариты ЩМП»
ENCLOSURES = [
    Enclosure("ЩМП 04", 0.400, 0.300, 0.155, "IP65"),
    Enclosure("ЩМП 05", 0.400, 0.400, 0.155, "IP65"),
    Enclosure("ЩМП 06", 0.500, 0.400, 0.155, "IP65"),
    Enclosure("ЩМП 07", 0.600, 0.400, 0.155, "IP65"),
    Enclosure("ЩМП 08", 0.650, 0.500, 0.220, "IP65"),
    Enclosure("ЩМП 09", 0.800, 0.600, 0.250, "IP65"),
    # текущая оболочка изделия (MES 40.40.21 «Провенто»), для сравнения
    Enclosure("MES 40.40.21", 0.400, 0.400, 0.210, "IP66"),
]

INSULATION = {
    "без изоляции": None,
    "ППУ 20 мм": (0.020, 0.025),
    "ППУ 30 мм": (0.030, 0.025),
    "ППУ 40 мм": (0.040, 0.025),
    "минвата 30 мм": (0.030, 0.040),
    "минвата 50 мм": (0.050, 0.040),
}


def u_value(thickness_m: float | None, lam: float | None) -> float:
    r = R_SI + D_STEEL / L_STEEL + R_SE
    if thickness_m:
        r += thickness_m / lam
    return 1.0 / r


def heater_power(enc: Enclosure, t_in: float, t_out: float, thickness, lam,
                 k: float, q_internal: float) -> float:
    u = u_value(thickness, lam)
    return u * enc.area * (t_in - t_out) * k - q_internal


def inside_temp(enc: Enclosure, p_heater: float, t_out: float, thickness, lam,
                k: float, q_internal: float) -> float:
    u = u_value(thickness, lam)
    return t_out + (p_heater + q_internal) / (u * enc.area * k)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tin", type=float, default=5.0, help="требуемая температура внутри, °C")
    ap.add_argument("--tout", type=float, default=-50.0, help="расчётная наружная температура, °C")
    ap.add_argument("--k", type=float, default=1.25, help="коэффициент запаса на тепловые мосты")
    ap.add_argument("--qin", type=float, default=15.0, help="тепловыделение аппаратуры, Вт")
    ap.add_argument("--tsummer", type=float, default=50.0, help="расчётная летняя температура снаружи, °C")
    ap.add_argument("--out", default="out/thermal_results.csv")
    args = ap.parse_args()

    rows = []
    for enc in ENCLOSURES:
        for ins_name, ins in INSULATION.items():
            thick, lam = (None, None) if ins is None else ins
            rows.append({
                "оболочка": enc.name,
                "габарит ВxШxГ, мм": f"{enc.h*1000:.0f}x{enc.w*1000:.0f}x{enc.d*1000:.0f}",
                "IP": enc.ip,
                "площадь, м2": round(enc.area, 3),
                "объём, л": round(enc.volume * 1000),
                "изоляция": ins_name,
                "U, Вт/(м2*К)": round(u_value(thick, lam), 3),
                "теплопотери при ΔT, Вт": round(u_value(thick, lam) * enc.area * (args.tin - args.tout) * args.k, 1),
                "требуемая мощность обогрева, Вт": round(heater_power(enc, args.tin, args.tout, thick, lam, args.k, args.qin), 1),
                "T внутри при 45 Вт, °C": round(inside_temp(enc, 45.0, args.tout, thick, lam, args.k, args.qin), 1),
                "T внутри при 90 Вт, °C": round(inside_temp(enc, 90.0, args.tout, thick, lam, args.k, args.qin), 1),
                "T внутри летом без обогрева, °C": round(inside_temp(enc, 0.0, args.tsummer, thick, lam, args.k, args.qin), 1),
            })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    print(f"T внутри = {args.tin:+.0f} °C, T наружная = {args.tout:+.0f} °C, k = {args.k}, Q внутр = {args.qin} Вт")
    print(f"{'оболочка':<14}{'изоляция':<14}{'U':>7}{'Pтреб':>9}{'T@45':>9}{'T@90':>9}")
    for r in rows:
        print(f"{r['оболочка']:<14}{r['изоляция']:<14}{r['U, Вт/(м2*К)']:>7}"
              f"{r['требуемая мощность обогрева, Вт']:>9}{r['T внутри при 45 Вт, °C']:>9}"
              f"{r['T внутри при 90 Вт, °C']:>9}")
    print(f"\nсохранено: {out}")


if __name__ == "__main__":
    main()
