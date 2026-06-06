from pathlib import Path
from typing import List

from pydantic import BaseModel


class FoundFiles(BaseModel):
    """
    Структура данных для хранения путей к найденным файлам.
    """
    xlsx_files: List[Path]
    png_files: List[Path]


def scan_data_directory(directory: Path) -> FoundFiles:
    """
    Сканирует указанную директорию на наличие .xlsx и .png файлов.

    Функция ищет файлы с расширениями .xlsx и .png без рекурсивного
    обхода вложенных папок.

    Args:
        directory: Путь к директории для сканирования.

    Returns:
        Объект FoundFiles, содержащий отсортированные списки путей
        к .xlsx и .png файлам. Если директория не существует,
        возвращает объект с пустыми списками.
    """
    if not directory.is_dir():
        return FoundFiles(xlsx_files=[], png_files=[])

    xlsx_files = sorted(directory.glob("*.xlsx"))
    png_files = sorted(directory.glob("*.png"))

    return FoundFiles(xlsx_files=xlsx_files, png_files=png_files)