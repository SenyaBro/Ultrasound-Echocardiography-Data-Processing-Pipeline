import datetime
from typing import Dict, Optional

from pydantic import BaseModel, Field


# --- Модели для сырых данных ---
# Эти модели представляют данные в том виде, в котором они извлекаются
# из одного исходного файла.

class PngData(BaseModel):
    """Данные, извлеченные из одного PNG-файла (вероятно, с помощью OCR)."""
    # Все поля опциональны, так как OCR может не справиться с распознаванием.
    name: Optional[str] = None
    was_born: Optional[datetime.date] = None
    time: Optional[datetime.time] = None
    hr: Optional[float] = None
    ef: Optional[float] = None
    edv: Optional[float] = None
    esv: Optional[float] = None
    

class SegmentMetrics(BaseModel):
    """Метрики для одного сегмента сердца, извлеченные из XLSX-файла."""
    strain_percent: float
    strain_sr_1_s: float
    # Псевдоним (alias) используется, если имя столбца в исходном XLSX
    # отличается от желаемого имени атрибута в Python.
    strain_time_to_peak_strain_ms: float = Field(
        ..., alias="strain_Time_to_Peak_Strain_ms"
    )


class XlsxData(BaseModel):
    """Все релевантные данные, извлеченные из одного XLSX-файла."""
    study_date: datetime.date
    study_time: Optional[datetime.time] = None
    # Словарь, сопоставляющий имена сегментов (например, "BAS") с их метриками.
    segments: Dict[str, SegmentMetrics]


# --- Модели для промежуточного Long-формата ---
# Эти модели представляют нормализованные данные в "длинном" формате, которые
# будут храниться в промежуточных файлах (например, CSV) перед сборкой
# итоговой "широкой" таблицы.

class StudyRecord(BaseModel):
    """
    Представляет одну строку в промежуточной таблице 'studies'.
    Агрегирует данные из разных источников для одного исследования и включает
    поля, которые будут заполняться вручную позже.
    """
    study_id: str  # Уникальный идентификатор, например, базовое имя файла 'patient_123'

    # Данные из PNG
    name: str
    esv: float
    edv: float
    ef: float

    # Данные из XLSX
    date: datetime.date

    # Поля для ручного ввода, помеченные как Optional.
    sex: Optional[str] = None
    age: Optional[int] = None
    mid_trans_0_1: Optional[int] = None
    mid_obl_0_1: Optional[int] = None
    basal_trans_0_1: Optional[int] = None
    basal_obl_0_1: Optional[int] = None
    mid_apical_obl_0_1: Optional[int] = None
    basal_apical_obl_0_1: Optional[int] = None
    basal_mid_obl_0_1: Optional[int] = None


class SegmentRecord(BaseModel):
    """Представляет одну строку в промежуточной таблице 'segments'."""
    study_id: str      # Внешний ключ для связи с StudyRecord
    segment_name: str  # Например, "BAS", "MA" и т.д.

    # Данные из XLSX
    strain_percent: float
    strain_sr_1_s: float
    strain_time_to_peak_strain_ms: float

    # Поле для ручного ввода, помеченное как Optional.
    chord_attachment_0_1: Optional[int] = None