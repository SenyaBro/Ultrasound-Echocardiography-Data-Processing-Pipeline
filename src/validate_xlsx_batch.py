import pandas as pd
from pathlib import Path
from typing import List, Dict, Any

# Импортируем парсер из нашего проекта.
# Предполагается, что скрипт запускается из корневой папки проекта
# (например, future_eng) с помощью `python -m src.validate_xlsx_batch`.
from src.xlsx_extractor import parse_xlsx_file


def main():
    """
    Выполняет массовую валидацию .xlsx файлов в указанной папке
    и сохраняет детальный отчет в формате CSV.
    """
    # 1. Определяем папку с данными и путь для сохранения отчета
    from src.constants import DATA_DIR
    data_dir = DATA_DIR
    # Отчет будет сохранен в той же папке, где запускается скрипт
    report_path = Path("xlsx_validation_report.csv")

    print(f"Начинаю валидацию .xlsx файлов в папке:\n{data_dir}\n")

    xlsx_files = sorted(data_dir.glob("*.xlsx"))

    if not xlsx_files:
        print("В указанной папке не найдено .xlsx файлов.")
        return

    print(f"Найдено {len(xlsx_files)} файлов. Начинаю обработку...")

    validation_results: List[Dict[str, Any]] = []

    # 2. Для каждого файла вызываем parse_xlsx_file
    for file_path in xlsx_files:
        try:
            xlsx_data = parse_xlsx_file(file_path)
            # Успешный случай
            validation_results.append({
                "file_name": file_path.name,
                "status": "ok",
                "study_date": xlsx_data.study_date,
                "study_time": xlsx_data.study_time,
                "segment_count": len(xlsx_data.segments),
                "segment_names": ", ".join(xlsx_data.segments.keys()),
                "error": None,
            })
        except (ValueError, FileNotFoundError, KeyError) as e:
            # Случай с ошибкой
            validation_results.append({
                "file_name": file_path.name,
                "status": "error",
                "study_date": None,
                "study_time": None,
                "segment_count": None,
                "segment_names": None,
                "error": str(e),
            })

    # 3. Собираем результат в pandas DataFrame и сохраняем в CSV
    report_df = pd.DataFrame(validation_results)
    report_df.to_csv(report_path, index=False, encoding="utf-8-sig")
    print(f"\n\u2705 Валидация завершена. Отчет сохранен в:\n{report_path.resolve()}")


if __name__ == "__main__":
    main()