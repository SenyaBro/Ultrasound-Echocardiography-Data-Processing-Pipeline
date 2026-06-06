import pandas as pd
from pathlib import Path
from typing import List, Dict, Any

# Импортируем парсер из нашего проекта.
# Предполагается, что скрипт запускается из корневой папки проекта
# с помощью `python -m src.validate_png_batch`.
from src.png_extractor import parse_png_file


def main():
    """
    Выполняет массовую валидацию .png файлов в указанной папке
    и сохраняет детальный отчет в формате CSV, сравнивая сырые
    и нормализованные данные.
    """
    # 1. Определяем папку с данными и путь для сохранения отчета
    from src.constants import DATA_DIR
    data_dir = DATA_DIR
    report_path = Path("png_validation_report.csv")

    print(f"Начинаю валидацию .png файлов в папке:\n{data_dir}\n")

    png_files = sorted(data_dir.glob("*.png"))

    if not png_files:
        print("В указанной папке не найдено .png файлов.")
        return

    print(f"Найдено {len(png_files)} файлов. Начинаю обработку...")

    validation_results: List[Dict[str, Any]] = []
    # Список полей для итерации, чтобы избежать дублирования кода
    fields = ["name", "was_born", "time", "hr", "ef", "edv", "esv"]

    # 2. Для каждого файла вызываем parse_png_file
    for file_path in png_files:
        try:
            normalized_data, raw_data = parse_png_file(file_path)
            normalized_dict = normalized_data.model_dump()

            # Успешный случай
            row = {
                "file_name": file_path.name,
                "status": "ok",
                "error": None,
            }
            for field in fields:
                row[f"{field}_raw"] = raw_data.get(field, "").strip()
                row[field] = normalized_dict.get(field)

            validation_results.append(row)

        except Exception as e:
            # Случай с ошибкой во время парсинга
            row = {
                "file_name": file_path.name,
                "status": "error",
                "error": str(e),
            }
            # Заполняем остальные колонки пустыми значениями
            for field in fields:
                row[f"{field}_raw"] = None
                row[field] = None

            validation_results.append(row)

    # 3. Собираем результат в pandas DataFrame
    # Определяем точный порядок колонок для отчета
    report_columns = ["file_name", "status"]
    for field in fields:
        report_columns.append(f"{field}_raw")
        report_columns.append(field)
    report_columns.append("error")

    report_df = pd.DataFrame(validation_results, columns=report_columns)

    # 4. Сохраняем CSV-отчёт
    try:
        report_df.to_csv(report_path, index=False, encoding="utf-8-sig")
        print(
            f"\n\u2705 Валидация завершена. Отчет сохранен в:\n{report_path.resolve()}"
        )
    except Exception as e:
        print(f"\n\u274c ОШИБКА при сохранении отчета: {e}")


if __name__ == "__main__":
    main()