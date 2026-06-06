import re
from datetime import date, datetime, time
from pathlib import Path
from typing import Dict, Optional, Tuple

import pandas as pd

from .constants import SEGMENTS
from .models import SegmentMetrics, XlsxData


def _find_study_date_and_time(
    df: pd.DataFrame,
) -> Optional[Tuple[date, Optional[time]]]:
    """
    Находит дату и время исследования в DataFrame, используя регулярные выражения.

    Сначала ищет полный формат "Date of document: YYYY-MM-DD HH:MM:SS".
    Если не находит, ищет запасной вариант "Clip date info : YYYY-MM-DD".
    """
    # Паттерн для полного формата с датой и временем
    full_pattern = re.compile(r"Date of document: (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")
    # Паттерн для запасного варианта только с датой
    fallback_pattern = re.compile(r"Clip date info : (\d{4}-\d{2}-\d{2})")

    full_match_str = None
    fallback_match_str = None

    # Проходим по всем ячейкам в поисках совпадений
    for cell in df.values.flatten():
        if not isinstance(cell, str):
            continue

        if not full_match_str:
            match = full_pattern.search(cell)
            if match:
                full_match_str = match.group(1)

        if not fallback_match_str:
            match = fallback_pattern.search(cell)
            if match:
                fallback_match_str = match.group(1)

    if full_match_str:
        dt_obj = datetime.strptime(full_match_str, "%Y-%m-%d %H:%M:%S")
        return dt_obj.date(), dt_obj.time()

    if fallback_match_str:
        dt_obj = datetime.strptime(fallback_match_str, "%Y-%m-%d")
        return dt_obj.date(), None

    return None


def _find_segment_table_start(df: pd.DataFrame) -> Optional[int]:
    """
    Находит номер строки, с которой начинаются заголовки таблицы сегментов.

    Ищет строку, в которой присутствует ячейка 'Segment'.
    """
    for r, row in enumerate(df.itertuples(index=False, name=None)):
        for cell in row:
            if isinstance(cell, str) and cell.strip() == "Segment":
                return r  # Возвращаем номер строки с заголовками
    return None


def parse_xlsx_file(path: Path) -> XlsxData:
    """
    Парсит один XLSX-файл, извлекая дату исследования и данные по 18 сегментам.

    Args:
        path: Путь к XLSX-файлу.

    Returns:
        Объект XlsxData с извлеченными данными.

    Raises:
        FileNotFoundError: Если файл не найден.
        ValueError: Если структура файла некорректна или не удалось найти
                    необходимые данные (дата, таблица сегментов).
    """
    if not path.is_file():
        raise FileNotFoundError(f"Файл не найден: {path}")

    try:
        # Загружаем первый лист без автоматического определения заголовка
        df_raw = pd.read_excel(path, header=None, engine="openpyxl")
    except Exception as e:
        raise ValueError(f"Ошибка чтения файла {path}: {e}")

    # 1. Извлекаем дату и время исследования, используя helper-функцию
    date_time_tuple = _find_study_date_and_time(df_raw)
    if not date_time_tuple:
        raise ValueError(f"Не удалось найти дату исследования в файле {path}")
    study_date, study_time = date_time_tuple

    # 2. Ищем стартовую строку таблицы сегментов
    header_row_num = _find_segment_table_start(df_raw)
    if header_row_num is None:
        raise ValueError(f"Не удалось найти таблицу сегментов в файле {path}")

    # 3. Перечитываем файл, указав правильную строку для заголовков
    df_segments = pd.read_excel(path, header=header_row_num, engine="openpyxl")

    # 4. Стандартизируем имена колонок и проверяем их наличие
    df_segments.columns = df_segments.columns.str.strip()
    column_map = {
        "Segment": "segment_name",
        "Strain (%)": "strain_percent",
        "Strain Rate (1/s)": "strain_sr_1_s",
        "Time to Peak Strain (ms)": "strain_Time_to_Peak_Strain_ms",
    }
    df_segments.rename(columns=column_map, inplace=True)

    required_cols = list(column_map.values())
    if not all(col in df_segments.columns for col in required_cols):
        missing = set(required_cols) - set(df_segments.columns)
        raise ValueError(f"В {path} отсутствуют колонки: {missing}")

    df_segments.set_index("segment_name", inplace=True)

    # 5. Собираем данные по каждому требуемому сегменту
    segments_data: Dict[str, SegmentMetrics] = {}
    for segment_name in SEGMENTS:
        if segment_name not in df_segments.index:
            raise ValueError(
                f"В файле {path} отсутствуют данные для сегмента: {segment_name}"
            )

        segment_row = df_segments.loc[segment_name]

        # Pydantic автоматически обработает alias для 'strain_Time_to_Peak_Strain_ms'
        metrics = SegmentMetrics.model_validate(segment_row.to_dict())
        segments_data[segment_name] = metrics

    return XlsxData(
        study_date=study_date, study_time=study_time, segments=segments_data
    )