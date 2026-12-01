#!/usr/bin/env python3
"""Ориентировочная стоимость термошкафа по типоразмерам ЩМП.

Складывает: корпус + климатический комплект + комплектующие изделия +
сборочные работы. Цены — data/prices.csv и data/components.csv,
расчётная мощность обогрева — out/thermal_results.csv (вариант ППУ 20 мм).
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

HEATER_W = 45.0
RESERVE = 1.15           # запас по мощности обогрева
INSULATION_SHARE = 0.85  # доля площади корпуса под изоляцию (5 сторон + дверь)
KEYS = ("цена_мин", "цена_тип", "цена_макс")


def read_csv(path: str, delimiter: str = ";") -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def num(row: dict, key: str) -> float:
    return float(row[key].replace(",", "."))


def find(rows: list[dict], prefix: str, field: str = "позиция") -> dict:
    for row in rows:
        if row[field].startswith(prefix):
            return row
    raise KeyError(prefix)


def components_total(rows: list[dict]) -> dict[str, float]:
    return {k: sum(num(r, "кол.") * num(r, k) for r in rows) for k in KEYS}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", default="data/prices.csv")
    ap.add_argument("--components", default="data/components.csv")
    ap.add_argument("--thermal", default="out/thermal_results.csv")
    ap.add_argument("--insulation", default="ППУ 20 мм")
    ap.add_argument("--out", default="out/цены-ЩМП.csv")
    args = ap.parse_args()

    prices = read_csv(args.prices)
    comps = components_total(read_csv(args.components))
    thermal = [r for r in read_csv(args.thermal, ",")
               if r["изоляция"] == args.insulation and r["оболочка"].startswith("ЩМП")]

    heater = find(prices, "Обогреватель")
    tstat = find(prices, "Термостат YCE-TNC")
    tstat_no = find(prices, "Термостат YCE-TNO")
    tstat_em = find(prices, "Термостат аварийный")
    fan = find(prices, "Вентилятор с фильтром")
    ins = find(prices, "Теплоизоляция")
    misc = find(prices, "Крепёж, расходники")
    hours_do = find(prices, "Доработка корпуса")
    hours_as = find(prices, "Сборка и наладка")
    rate = find(prices, "Ставка нормо-часа")

    rows = []
    for t in thermal:
        body = find(prices, t["оболочка"])
        area = float(t["площадь, м2"])
        p_req = float(t["требуемая мощность обогрева, Вт"])
        heaters = max(1, math.ceil(p_req * RESERVE / HEATER_W))
        ins_area = round(area * INSULATION_SHARE, 2)

        def climate(key: str) -> float:
            return (num(ins, key) * ins_area + num(heater, key) * heaters
                    + num(tstat, key) * 2 + num(tstat_no, key) + num(tstat_em, key)
                    + num(fan, key) + num(misc, key))

        mat = {k: num(body, k) + climate(k) + comps[k] for k in KEYS}
        hours = {k: num(hours_do, k) + num(hours_as, k) for k in KEYS}
        work = {k: hours[k] * num(rate, k) for k in KEYS}

        rows.append({
            "типоразмер": t["оболочка"],
            "габарит В×Ш×Г, мм": t["габарит ВxШxГ, мм"],
            "обогрев, Вт": int(heaters * HEATER_W),
            "корпус, ₽": round(num(body, "цена_тип")),
            "климатика, ₽": round(climate("цена_тип")),
            "комплектующие, ₽": round(comps["цена_тип"]),
            "материалы, ₽ (мин)": round(mat["цена_мин"]),
            "материалы, ₽ (тип)": round(mat["цена_тип"]),
            "материалы, ₽ (макс)": round(mat["цена_макс"]),
            "работы, н/ч": hours["цена_тип"],
            "работы, ₽ (тип)": round(work["цена_тип"]),
            "итого, ₽ (мин)": round(mat["цена_мин"] + work["цена_мин"]),
            "итого, ₽ (тип)": round(mat["цена_тип"] + work["цена_тип"]),
            "итого, ₽ (макс)": round(mat["цена_макс"] + work["цена_макс"]),
        })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
        wr.writeheader()
        wr.writerows(rows)

    print(f"комплектующие (тип): {comps['цена_тип']:,.0f} ₽".replace(",", " "))
    print(f"{'типоразмер':<10}{'габарит':<14}{'корпус':>8}{'климат':>8}{'компл':>8}{'материалы':>11}{'работы':>8}{'итого':>9}")
    for r in rows:
        print(f"{r['типоразмер']:<10}{r['габарит В×Ш×Г, мм']:<14}{r['корпус, ₽']:>8}"
              f"{r['климатика, ₽']:>8}{r['комплектующие, ₽']:>8}"
              f"{r['материалы, ₽ (тип)']:>11}{r['работы, ₽ (тип)']:>8}{r['итого, ₽ (тип)']:>9}")
    print(f"\nсохранено: {out}")


if __name__ == "__main__":
    main()
