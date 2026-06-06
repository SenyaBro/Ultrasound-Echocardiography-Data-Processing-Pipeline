import argparse
from pathlib import Path

from constants import DATA_DIR
from pairing import create_pairing_manifest
from scanner import scan_data_directory
from xlsx_extractor import parse_xlsx_file
from png_extractor import parse_png_file_stub


def main():
    """
    Основная точка входа для запуска пайплайна.

    Скрипт выполняет следующие шаги:
    1. Определяет директорию с данными (из аргумента командной строки или по умолчанию).
    2. Сканирует директорию в поиске .xlsx и .png файлов.
    3. Сопоставляет найденные файлы по базовому имени.
    4. Запускает извлечение данных из каждой сопоставленной пары.
    5. Выводит в консоль сводку по результатам всех этапов.
    """
    parser = argparse.ArgumentParser(
        description="Запускает пайплайн сканирования и сопоставления файлов для УЗИ."
    )
    parser.add_argument(
        "data_dir",
        nargs="?",
        type=Path,
        default=DATA_DIR,
        help=f"Путь к папке с данными. По умолчанию: {DATA_DIR}",
    )
    args = parser.parse_args()

    print(f"1. Сканирование директории: {args.data_dir}")
    found_files = scan_data_directory(args.data_dir)

    num_xlsx = len(found_files.xlsx_files)
    num_png = len(found_files.png_files)

    print(f"   - Найдено .xlsx файлов: {num_xlsx}")
    print(f"   - Найдено .png файлов: {num_png}")

    if not num_xlsx and not num_png:
        print("\nФайлы для обработки не найдены. Завершение работы.")
        return

    print("\n2. Сопоставление файлов по базовым именам...")
    manifest = create_pairing_manifest(found_files)

    print("\n--- Сводка сканирования ---")
    print(f"Успешно сопоставлено пар: {len(manifest.paired)}")
    print(f"Осталось без пары .xlsx: {len(manifest.xlsx_only)}")
    print(f"Осталось без пары .png: {len(manifest.png_only)}")
    print("--------------------------")

    if not manifest.paired:
        print("\nНет сопоставленных пар для обработки. Завершение работы.")
        return

    print("\n3. Извлечение данных из сопоставленных пар...")

    successful_parses = []
    failed_parses = []

    for pair in manifest.paired:
        try:
            print(f" - Обработка {pair.study_id}...")
            # Шаг 3.1: Извлечение данных из XLSX
            xlsx_data = parse_xlsx_file(pair.xlsx_path)
            # Шаг 3.2: Извлечение данных из PNG (используем заглушку)
            png_data = parse_png_file_stub(pair.png_path)

            successful_parses.append(pair.study_id)
            print(f"   \u2713 Успешно. Дата: {xlsx_data.study_date}, Пациент: {png_data.name}")

        except (ValueError, FileNotFoundError) as e:
            print(f"   \u2717 ОШИБКА при обработке {pair.study_id}: {e}")
            failed_parses.append(pair.study_id)

    print("\n--- Сводка обработки ---")
    print(f"Успешно обработано пар: {len(successful_parses)}")
    print(f"Не удалось обработать: {len(failed_parses)}")
    print("------------------------")


if __name__ == "__main__":
    main()