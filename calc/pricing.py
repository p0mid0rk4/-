#!/usr/bin/env python3
"""Ориентировочная стоимость термошкафа по типоразмерам ЩМП.

Складывает: корпус + теплоизоляция + обогрев + термостаты + вентиляция +
расходники + сборочные работы. Цены берутся из data/prices.csv,
расчётная мощность обогрева — из out/thermal_results.csv (вариант ППУ 20 мм).
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

HEATER_W = 45.0
RESERVE = 1.15          # запас по мощности обогрева
INSULATION_SHARE = 0.85  # доля площади корпуса, закрываемая изоляцией (5 сторон + дверь)


def read_prices(path: str) -> dict[str, dict]:
    with open(path, encoding="utf-8") as f:
        return {r["позиция"]: r for r in csv.DictReader(f, delimiter=";")}


def price_of(prices: dict, prefix: str) -> dict:
    for name, row in prices.items():
        if name.startswith(prefix):
            return row
    raise KeyError(prefix)


def num(row: dict, key: str) -> float:
    return float(row[key].replace(",", "."))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", default="data/prices.csv")
    ap.add_argument("--thermal", default="out/thermal_results.csv")
    ap.add_argument("--insulation", default="ППУ 20 мм")
    ap.add_argument("--out", default="out/цены-ЩМП.csv")
    args = ap.parse_args()

    prices = read_prices(args.prices)
    thermal = list(csv.DictReader(open(args.thermal, encoding="utf-8")))
    thermal = [r for r in thermal if r["изоляция"] == args.insulation and r["оболочка"].startswith("ЩМП")]

    heater = prices["Обогреватель на DIN-рейку 45 Вт EKF heater-click-45-20"]
    tstat = prices["Термостат YCE-TNC-00-60 (обогрев)"]
    tstat_no = prices["Термостат YCE-TNO-00-60 (вентиляция)"]
    tstat_em = prices["Термостат аварийный 70 °C"]
    fan = prices["Вентилятор с фильтром IP54, 230 В"]
    ins = prices["Теплоизоляция ППУ 20 мм"]
    misc = prices["Крепёж, расходники, уплотнитель"]
    hours_do = prices["Доработка корпуса (изоляция, сверление, монтаж)"]
    hours_as = prices["Сборка и наладка изделия"]
    rate = prices["Ставка нормо-часа"]

    rows = []
    for t in thermal:
        size = t["оболочка"]                      # «ЩМП 04»
        body = price_of(prices, size)
        area = float(t["площадь, м2"])
        p_req = float(t["требуемая мощность обогрева, Вт"])
        heaters = max(1, math.ceil(p_req * RESERVE / HEATER_W))
        ins_area = round(area * INSULATION_SHARE, 2)

        def total(key: str) -> float:
            s = num(body, key) + num(ins, key) * ins_area
            s += num(heater, key) * heaters
            s += num(tstat, key) * 2 + num(tstat_no, key) + num(tstat_em, key)
            s += num(fan, key) + num(misc, key)
            return s

        mat_min, mat_typ, mat_max = total("цена_мин"), total("цена_тип"), total("цена_макс")
        h_min = num(hours_do, "цена_мин") + num(hours_as, "цена_мин")
        h_typ = num(hours_do, "цена_тип") + num(hours_as, "цена_тип")
        h_max = num(hours_do, "цена_макс") + num(hours_as, "цена_макс")
        work_min = h_min * num(rate, "цена_мин")
        work_typ = h_typ * num(rate, "цена_тип")
        work_max = h_max * num(rate, "цена_макс")

        rows.append({
            "типоразмер": size,
            "габарит В×Ш×Г, мм": t["габарит ВxШxГ, мм"],
            "корпус IP65, ₽": int(num(body, "цена_тип")),
            "площадь изоляции, м²": ins_area,
            "обогрев, Вт": int(heaters * HEATER_W),
            "обогревателей 45 Вт, шт": heaters,
            "материалы, ₽ (мин)": round(mat_min),
            "материалы, ₽ (тип)": round(mat_typ),
            "материалы, ₽ (макс)": round(mat_max),
            "работы, н/ч": h_typ,
            "работы, ₽ (тип)": round(work_typ),
            "итого, ₽ (мин)": round(mat_min + work_min),
            "итого, ₽ (тип)": round(mat_typ + work_typ),
            "итого, ₽ (макс)": round(mat_max + work_max),
        })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
        wr.writeheader()
        wr.writerows(rows)

    print(f"{'типоразмер':<10}{'габарит':<16}{'корпус':>9}{'обогр':>7}{'материалы':>12}{'работы':>9}{'итого':>10}")
    for r in rows:
        print(f"{r['типоразмер']:<10}{r['габарит В×Ш×Г, мм']:<16}{r['корпус IP65, ₽']:>9}"
              f"{r['обогрев, Вт']:>7}{r['материалы, ₽ (тип)']:>12}{r['работы, ₽ (тип)']:>9}"
              f"{r['итого, ₽ (тип)']:>10}")
    print(f"\nсохранено: {out}")


if __name__ == "__main__":
    main()
