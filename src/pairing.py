from pathlib import Path
from typing import List

from pydantic import BaseModel

from .scanner import FoundFiles


class FilePair(BaseModel):
    """
    Структура для хранения сопоставленной пары .xlsx и .png файлов.
    """
    study_id: str  # Базовое имя файла, используется как уникальный ID
    xlsx_path: Path
    png_path: Path


class PairingManifest(BaseModel):
    """
    Манифест, описывающий результат сопоставления файлов.
    Содержит списки для успешно сопоставленных пар и для файлов,
    оставшихся без пары.
    """
    paired: List[FilePair]
    xlsx_only: List[Path]
    png_only: List[Path]


def create_pairing_manifest(found_files: FoundFiles) -> PairingManifest:
    """
    Сопоставляет .xlsx и .png файлы по их базовому имени (stem).

    Args:
        found_files: Объект FoundFiles со списками найденных файлов.

    Returns:
        Объект PairingManifest с результатами сопоставления.
    """
    xlsx_map = {file.stem: file for file in found_files.xlsx_files}
    png_map = {file.stem: file for file in found_files.png_files}

    xlsx_stems = set(xlsx_map.keys())
    png_stems = set(png_map.keys())

    # Находим пересечение - это и есть наши пары
    paired_stems = sorted(list(xlsx_stems.intersection(png_stems)))

    # Находим файлы, оставшиеся без пары
    xlsx_only_stems = sorted(list(xlsx_stems - png_stems))
    png_only_stems = sorted(list(png_stems - xlsx_stems))

    paired_list = [
        FilePair(
            study_id=stem,
            xlsx_path=xlsx_map[stem],
            png_path=png_map[stem]
        ) for stem in paired_stems
    ]

    return PairingManifest(
        paired=paired_list,
        xlsx_only=[xlsx_map[stem] for stem in xlsx_only_stems],
        png_only=[png_map[stem] for stem in png_only_stems],
    )