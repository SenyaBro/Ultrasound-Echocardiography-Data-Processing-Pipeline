import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from tqdm import tqdm

from src.constants import TARGET_COLUMNS
from src.pairing import create_pairing_manifest
from src.scanner import scan_data_directory
from src.xlsx_extractor import parse_xlsx_file
from src.png_extractor import parse_png_file
from src.models import PngData, XlsxData



def calculate_completeness_score(row: pd.Series, score_fields: List[str]) -> int:
    """
    Рассчитывает "оценку полноты" для строки DataFrame.
    Считает количество непустых/ненулевых полей из заданного списка.
    """
    score = 0
    for field in score_fields:
        if field in row.index and pd.notna(row[field]) and row[field] is not None:
            score += 1
    return score


def main():
    """
    Основная функция для сборки, дедупликации и экспорта финального датасета.
    """
    # --- Конфигурация ---
    from src.constants import DATA_DIR
    TEMPLATE_PATH = Path("strain_template.csv")
    RAW_OUTPUT_PATH = Path("final_dataset_raw.csv")
    DEDUP_OUTPUT_PATH = Path("final_dataset_dedup.csv")
    DUPLICATES_REPORT_PATH = Path("duplicates_review.csv")

    # Ключ для определения дубликатов
    DUPLICATE_KEY_FIELDS = ["name", "age", "date"]

    # Поля, которые учитываются при расчете completeness_score
    # Это все поля, которые мы ожидаем заполнить из XLSX и PNG
    COMPLETENESS_SCORE_FIELDS = [
        "name", "age", "date", "hr", "ef", "edv", "esv",
    ]
    # Добавляем сегментные метрики к полям для подсчета полноты
    for segment in [
        "BAS", "BA", "BAL", "BIL", "BI", "BIS", "MAS", "MA", "MAL", "MIL", "MI", "MIS",
        "AAS", "AA", "AAL", "AIL", "AI", "AIS",
    ]:
        COMPLETENESS_SCORE_FIELDS.extend([
            f"{segment}_strain_percent",
            f"{segment}_strain_sr_1_s",
            f"{segment}_strain_Time_to_Peak_Strain_ms",
        ])

    print("--- Запуск сборки финального датасета ---")

    # 1. Загружаем шаблон колонок
    if not TEMPLATE_PATH.exists():
        print(f"\n\u274c ОШИБКА: Файл шаблона не найден: {TEMPLATE_PATH}")
        return
    template_columns = pd.read_csv(TEMPLATE_PATH, nrows=0).columns.tolist()
    print(f"Шаблон колонок успешно загружен из {TEMPLATE_PATH.name}")

    # 2. Сканируем папку с данными
    print(f"\n2. Сканирование директории: {DATA_DIR}")
    found_files = scan_data_directory(DATA_DIR)
    print(f"   - Найдено .xlsx файлов: {len(found_files.xlsx_files)}")
    print(f"   - Найдено .png файлов: {len(found_files.png_files)}")

    # 3. Получаем pairing manifest
    print("\n3. Сопоставление файлов по базовым именам...")
    manifest = create_pairing_manifest(found_files)
    print(f"   - Успешно сопоставлено пар: {len(manifest.paired)}")
    print(f"   - Осталось без пары .xlsx: {len(manifest.xlsx_only)}")
    print(f"   - Осталось без пары .png: {len(manifest.png_only)}")

    if not manifest.paired:
        print("\nНет сопоставленных пар для обработки. Завершение работы.")
        return

    # 4. Обрабатываем каждую пару
    print("\n4. Извлечение данных из сопоставленных пар...")
    all_processed_rows: List[Dict[str, Any]] = []
    processed_count = 0
    failed_count = 0

    for pair in tqdm(manifest.paired, desc="Обработка пар (XLSX + PNG)"):
        current_row_data = {col: None for col in template_columns}
        current_row_data["_study_id"] = pair.study_id  # Временное поле для отладки
        current_row_data["_xlsx_path"] = str(pair.xlsx_path)
        current_row_data["_png_path"] = str(pair.png_path)


        xlsx_data: Optional[XlsxData] = None
        png_data: Optional[PngData] = None
        study_date_obj: Optional[date] = None

        try:
            xlsx_data = parse_xlsx_file(pair.xlsx_path)
            study_date_obj = xlsx_data.study_date
            current_row_data["date"] = xlsx_data.study_date.isoformat()
            if xlsx_data.study_time:
                current_row_data["time"] = xlsx_data.study_time.strftime("%H:%M:%S")

            for segment_name, metrics in xlsx_data.segments.items():
                current_row_data[f"{segment_name}_strain_percent"] = metrics.strain_percent
                current_row_data[f"{segment_name}_strain_sr_1_s"] = metrics.strain_sr_1_s
                current_row_data[f"{segment_name}_strain_Time_to_Peak_Strain_ms"] = (
                    metrics.strain_time_to_peak_strain_ms
                )
        except Exception as e:
            print(f"   \u2717 ОШИБКА при парсинге XLSX для {pair.study_id}: {e}")

        try:
            png_data, _ = parse_png_file(pair.png_path) # _ для raw_data, которая здесь не нужна
            current_row_data["name"] = png_data.name

            # Определяем точное имя колонки для возраста из шаблона (с учетом регистра)
            age_col_in_template = None
            for col in template_columns:
                if col.lower() == "age":
                    age_col_in_template = col
                    break

            # Рассчитываем возраст на момент исследования, если есть все необходимые данные
            if png_data.was_born and study_date_obj and age_col_in_template:
                born = png_data.was_born
                age = study_date_obj.year - born.year - ((study_date_obj.month, study_date_obj.day) < (born.month, born.day))
                current_row_data[age_col_in_template] = age
            elif age_col_in_template: # Если колонка 'age' есть в шаблоне, но возраст не удалось рассчитать
                current_row_data[age_col_in_template] = None

            current_row_data["hr"] = png_data.hr # Эти поля заполняются независимо от наличия даты рождения
            current_row_data["ef"] = png_data.ef
            current_row_data["edv"] = png_data.edv
            current_row_data["esv"] = png_data.esv

        except Exception as e:
            print(f"   \u2717 ОШИБКА при парсинге PNG для {pair.study_id}: {e}")

        # Если хотя бы один из экстракторов успешно отработал, добавляем строку
        if xlsx_data or png_data:
            all_processed_rows.append(current_row_data)
            processed_count += 1
        else:
            failed_count += 1

    print(f"\n   Успешно обработано {processed_count} пар.")
    print(f"   Не удалось обработать {failed_count} пар (обе ветки вернули ошибку).")

    # 5. Создаем RAW-датасет
    raw_df = pd.DataFrame(all_processed_rows)
    # Убедимся, что все колонки шаблона присутствуют, заполняем NaN
    for col in template_columns:
        if col not in raw_df.columns:
            raw_df[col] = None
    raw_df = raw_df[template_columns + ["_study_id", "_xlsx_path", "_png_path"]] # Включаем служебные поля для raw

    raw_df.to_csv(RAW_OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\n\u2705 RAW-датасет сохранен в: {RAW_OUTPUT_PATH.resolve()}")
    print(f"   Количество строк в RAW-датасете: {len(raw_df)}")

    # 6. Дедупликация
    print("\n6. Запуск дедупликации...")

    # Добавляем completeness_score
    raw_df["_completeness_score"] = raw_df.apply(
        lambda row: calculate_completeness_score(row, COMPLETENESS_SCORE_FIELDS), axis=1
    )

    # Создаем корректный ID для каждой группы дубликатов, правильно обрабатывая пропуски (NaN)
    raw_df["_duplicate_group_id"] = raw_df.groupby(DUPLICATE_KEY_FIELDS, dropna=False).ngroup()

    # Сортируем для дедупликации. Используем стабильную сортировку (mergesort),
    # чтобы при равенстве score сохранился исходный порядок строк и была выбрана первая.
    raw_df_sorted = raw_df.sort_values(
        by=["_duplicate_group_id", "_completeness_score"],
        ascending=[True, False],
        kind="mergesort"
    ).reset_index(drop=True)

    # Выбираем лучшую строку из каждой группы дубликатов
    deduplicated_df = raw_df_sorted.drop_duplicates(
        subset=DUPLICATE_KEY_FIELDS, keep="first"
    )

    # Определяем дубликаты, которые будут отброшены
    duplicates_to_review = raw_df_sorted[
        ~raw_df_sorted.index.isin(deduplicated_df.index)
    ]

    # Подготавливаем отчет по дубликатам
    duplicates_report_df = duplicates_to_review.copy()
    duplicates_report_df["duplicate_key_value"] = duplicates_report_df[DUPLICATE_KEY_FIELDS].apply(
        lambda x: str(x.to_dict()), axis=1
    )
    duplicates_report_df["keep_flag"] = False
    # Добавляем информацию о "лучшей" строке в группу дубликатов
    best_rows_info = deduplicated_df[[
        "_duplicate_group_id", "_study_id", "_completeness_score"
    ]].rename(columns={
        "_study_id": "kept_study_id",
        "_completeness_score": "kept_completeness_score"
    })
    duplicates_report_df = duplicates_report_df.merge(
        best_rows_info, on="_duplicate_group_id", how="left"
    )

    # Выбираем только нужные колонки для отчета по дубликатам
    duplicates_report_df = duplicates_report_df[[
        "_duplicate_group_id", "duplicate_key_value", "_study_id", "_xlsx_path", "_png_path",
        "_completeness_score", "kept_study_id", "kept_completeness_score", "keep_flag"
    ]]

    # Сохраняем отчет по дубликатам
    duplicates_report_df.to_csv(DUPLICATES_REPORT_PATH, index=False, encoding="utf-8-sig")
    print(f"\u2705 Отчет по дубликатам сохранен в: {DUPLICATES_REPORT_PATH.resolve()}")
    print(f"   Найдено {len(duplicates_report_df)} отброшенных дубликатов.")

    # 7. Сохраняем дедуплицированный датасет
    final_dedup_df = deduplicated_df[template_columns] # Только колонки из шаблона
    final_dedup_df.to_csv(DEDUP_OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\u2705 Дедуплицированный датасет сохранен в: {DEDUP_OUTPUT_PATH.resolve()}")
    print(f"   Количество строк после дедупликации: {len(final_dedup_df)}")

    # 8. Выводим summary
    print("\n--- Итоговая сводка ---")
    print(f"Обработано сопоставленных пар: {processed_count}")
    print(f"Строк в RAW-датасете: {len(raw_df)}")
    print(f"Групп дубликатов найдено: {raw_df['_duplicate_group_id'].nunique() - (1 if -1 in raw_df['_duplicate_group_id'].unique() else 0)}") # -1 для групп без дубликатов
    print(f"Строк в дедуплицированном датасете: {len(final_dedup_df)}")
    print(f"Строк, отправленных в отчет по дубликатам: {len(duplicates_report_df)}")
    print("-----------------------")


if __name__ == "__main__":
    main()
