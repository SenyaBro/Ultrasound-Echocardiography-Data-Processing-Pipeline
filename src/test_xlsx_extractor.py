from pathlib import Path

from src.xlsx_extractor import parse_xlsx_file

def run_test():
    """
    Выполняет тестовый запуск парсера на одном конкретном XLSX-файле.
    """
    # 1. Указываем путь к реальному файлу для теста
    file_path = Path(
        r"data/2026-03-24 033702 Multi.xlsx"
    )

    print(f"--- Тестирование парсера для файла: ---\n{file_path}\n")

    if not file_path.exists():
        print(f"\u274c ОШИБКА: Файл не найден. Проверьте правильность пути.")
        return

    try:
        # 2. Вызываем основную функцию парсера
        xlsx_data = parse_xlsx_file(file_path)

        # 3. Печатаем результаты в читаемом виде
        print("\u2705 Парсинг успешно завершен!\n")
        print(f"Дата исследования: {xlsx_data.study_date}")
        print(f"Найдено сегментов: {len(xlsx_data.segments)}")
        print(f"Список сегментов: {list(xlsx_data.segments.keys())}")

        print("\n--- Данные по первым 3 сегментам ---")
        for i, (name, metrics) in enumerate(xlsx_data.segments.items()):
            if i >= 3:
                break
            print(f"Сегмент: {name}")
            print(f"  - strain_percent: {metrics.strain_percent}")
            print(f"  - strain_sr_1_s: {metrics.strain_sr_1_s}")
            print(
                f"  - strain_Time_to_Peak_Strain_ms: {metrics.strain_time_to_peak_strain_ms}"
            )
        print("------------------------------------")

    except (ValueError, FileNotFoundError, KeyError) as e:
        print(f"\u274c ОШИBКА во время парсинга: {e}")


if __name__ == "__main__":
    run_test()