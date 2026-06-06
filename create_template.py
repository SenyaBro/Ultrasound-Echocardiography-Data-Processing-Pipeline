from pathlib import Path
import pandas as pd

# Папка, куда сохранить шаблон (текущая папка скрипта)
OUTPUT_DIR = Path(__file__).parent

# Имена выходных файлов
OUTPUT_XLSX = OUTPUT_DIR / "strain_template.xlsx"
OUTPUT_CSV = OUTPUT_DIR / "strain_template.csv"

# 18 сегментов
SEGMENTS = [
    "BAS", "BA", "BAL",
    "BIL", "BI", "BIS",
    "MAS", "MA", "MAL",
    "MIL", "MI", "MIS",
    "AAS", "AA", "AAL",
    "AIL", "AI", "AIS"
]

# Базовые переменные
BASE_COLUMNS = ["name", "date", "time", "sex", "age"]

# Общие эхокардиографические показатели
ECHO_COLUMNS = ["esv", "edv", "ef"]  # КСО, КДО, ФВ

# Количественные переменные стрейна
STRAIN_SUFFIXES = [
    "strain_percent",
    "strain_sr_1_s",
    "strain_Time_to_Peak_Strain_ms"
]

# Бинарная характеристика по каждому сегменту:
# есть / нет места прикрепления хорд
CHORD_ATTACHMENT_SUFFIX = "chord_attachment_0_1"

# Дополнительные бинарные характеристики типов/направлений хорд
CHORD_TYPE_COLUMNS = [
    "mid_trans_0_1",         # Срединные поперечные
    "mid_obl_0_1",           # Срединные косые
    "basal_trans_0_1",       # Базальные поперечные
    "basal_obl_0_1",         # Базальные косые
    "mid_apical_obl_0_1",    # Срединно-апикальные косые
    "basal_apical_obl_0_1",  # Базально-апикальные косые
    "basal_mid_obl_0_1"      # Базально-срединные косые
]


def build_columns() -> list[str]:
    columns = BASE_COLUMNS.copy()

    # Общие показатели
    columns.extend(ECHO_COLUMNS)

    # 3 переменные стрейна на каждый сегмент
    for segment in SEGMENTS:
        for suffix in STRAIN_SUFFIXES:
            columns.append(f"{segment}_{suffix}")

    # 1 бинарная переменная прикрепления хорд на каждый сегмент
    for segment in SEGMENTS:
        columns.append(f"{segment}_{CHORD_ATTACHMENT_SUFFIX}")

    # 7 дополнительных бинарных переменных типов/направлений хорд
    columns.extend(CHORD_TYPE_COLUMNS)

    return columns


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    all_columns = build_columns()
    df = pd.DataFrame(columns=all_columns)

    df.to_excel(OUTPUT_XLSX, index=False)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    print("Шаблон создан.")
    print(f"Excel: {OUTPUT_XLSX}")
    print(f"CSV:   {OUTPUT_CSV}")
    print(f"Базовых переменных: {len(BASE_COLUMNS)}")
    print(f"Общих эхо-показателей: {len(ECHO_COLUMNS)}")
    print(f"Сегментов: {len(SEGMENTS)}")
    print(f"Количественных переменных стрейна: {len(SEGMENTS) * len(STRAIN_SUFFIXES)}")
    print(f"Бинарных переменных прикрепления хорд по сегментам: {len(SEGMENTS)}")
    print(f"Бинарных переменных типов/направлений хорд: {len(CHORD_TYPE_COLUMNS)}")
    print(f"Всего столбцов: {len(all_columns)}")


if __name__ == "__main__":
    main()