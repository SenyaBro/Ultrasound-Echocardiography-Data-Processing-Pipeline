import pandas as pd
from pathlib import Path
from typing import List, Dict, Any

from src.xlsx_extractor import parse_xlsx_file


def main():
    """
    Основная функция для экспорта данных из XLSX в wide-формат.

    1. Читает структуру колонок из эталонного CSV-шаблона.
    2. Сканирует папку с данными на наличие .xlsx файлов.
    3. Парсит каждый .xlsx файл.
    4. Для каждого успешно распарсенного файла создает строку в "широком"
       формате, заполняя только доступные из XLSX данные.
    5. Сохраняет все строки в итоговый CSV-файл.
    """
    from src.constants import DATA_DIR
    data_dir = DATA_DIR
    # Путь к файлу-шаблону, откуда берется структура
    template_path = Path("strain_template.csv")
    # Путь для сохранения итогового файла
    output_path = Path("xlsx_only_export.csv")

    print("--- Запуск экспорта данных из XLSX в wide-формат ---")

    # 1. Читаем точный список и порядок колонок из шаблона
    if not template_path.exists():
        print(f"\n\u274c ОШИБКА: Файл шаблона не найден: {template_path}")
        return
    template_columns = pd.read_csv(template_path, nrows=0).columns.tolist()
    print(f"Шаблон колонок успешно загружен из {template_path.name}")

    # 2. Проходим по всем .xlsx в папке
    xlsx_files = sorted(data_dir.glob("*.xlsx"))
    if not xlsx_files:
        print(f"\nВ папке {data_dir} не найдено .xlsx файлов.")
        return
    print(f"Найдено {len(xlsx_files)} .xlsx файлов. Начинаю обработку...")

    processed_rows: List[Dict[str, Any]] = []

    for file_path in xlsx_files:
        try:
            # 3. Для каждого файла вызываем parse_xlsx_file
            xlsx_data = parse_xlsx_file(file_path)

            # 4. Создаем одну wide-строку
            # Сначала все поля инициализируем пустыми значениями
            row_data = {col: None for col in template_columns}

            # Заполняем дату и время
            row_data["date"] = xlsx_data.study_date.isoformat()
            if "time" in row_data and xlsx_data.study_time:
                row_data["time"] = xlsx_data.study_time.strftime("%H:%M:%S")

            # Заполняем все 18 сегментов × 3 метрики
            for segment_name, metrics in xlsx_data.segments.items():
                row_data[f"{segment_name}_strain_percent"] = metrics.strain_percent
                row_data[f"{segment_name}_strain_sr_1_s"] = metrics.strain_sr_1_s
                row_data[f"{segment_name}_strain_Time_to_Peak_Strain_ms"] = (
                    metrics.strain_time_to_peak_strain_ms
                )

            processed_rows.append(row_data)
            print(f"  \u2713 {file_path.name} - обработан")

        except (ValueError, FileNotFoundError, KeyError) as e:
            print(f"  \u274c {file_path.name} - ОШИБКА: {e}")

    # 5. Сохраняем итоговый CSV
    if not processed_rows:
        print("\nНе удалось обработать ни одного файла. Итоговый файл не создан.")
        return

    output_df = pd.DataFrame(processed_rows, columns=template_columns)
    output_df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n\u2705 Экспорт завершен. Обработано {len(processed_rows)} файлов.")
    print(f"Результат сохранен в: {output_path.resolve()}")


if __name__ == "__main__":
    main()