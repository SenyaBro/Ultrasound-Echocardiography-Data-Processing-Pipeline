import os
# Отключаем oneDNN (MKLDNN) во фреймворке PaddlePaddle для стабильной работы на CPU без падений
os.environ['PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT'] = '0'

import re
from datetime import date, datetime, time
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageOps

# --- Инициализация PaddleOCR ---
_OCR_READER = None

def _get_ocr_reader():
    global _OCR_READER
    if _OCR_READER is None:
        import paddle
        paddle.set_flags({'FLAGS_use_onednn': False})
        from paddleocr import PaddleOCR
        # Инициализация PaddleOCR для CPU без вывода лишних логов
        _OCR_READER = PaddleOCR(lang='ru')
    return _OCR_READER
# ------------------------------

from .models import PngData
from .png_layout import LAYOUT

# --- Функции предобработки изображений ---


def _preprocess_for_numeric(image: Image.Image) -> Image.Image:
    """Предобработка для числовых полей: инверсия, увеличение в 3 раза, белые поля, контраст."""
    image = image.convert("RGB")
    image = ImageOps.invert(image)
    w, h = image.size
    upscaled_img = image.resize((w * 3, h * 3), Image.Resampling.LANCZOS)
    padded_img = ImageOps.expand(upscaled_img, border=15, fill="white")
    gray_img = padded_img.convert("L")
    return ImageOps.autocontrast(gray_img)


def _preprocess_for_name(image: Image.Image) -> Image.Image:
    """Предобработка для текстового поля 'name': инверсия, сильное увеличение, белые поля, бинаризация."""
    image = image.convert("RGB")
    image = ImageOps.invert(image)
    w, h = image.size
    upscaled_img = image.resize((w * 3, h * 3), Image.Resampling.LANCZOS)
    padded_img = ImageOps.expand(upscaled_img, border=15, fill="white")
    gray_img = padded_img.convert("L")
    return gray_img.point(lambda x: 0 if x < 150 else 255, "1")


# --- Вспомогательные функции для нормализации ---


def _normalize_float(text: Optional[str]) -> Optional[float]:
    """Извлекает первое число (целое или с плавающей точкой) из строки."""
    if not text:
        return None
    try:
        # Ищем число, которое может содержать точку или запятую как разделитель
        match = re.search(r"[-+]?\d*[\.,]?\d+", text)
        if match:
            # Заменяем запятую на точку для корректного преобразования
            return float(match.group(0).replace(",", "."))
    except (ValueError, TypeError):
        return None
    return None


def _normalize_date(text: Optional[str]) -> Optional[date]:
    if not text:
        return None

    parts = re.findall(r"\d+", text)
    if len(parts) < 3:
        return None

    cleaned_text = ".".join(parts[:3])

    for fmt in ("%d.%m.%Y", "%Y.%m.%d"):
        try:
            return datetime.strptime(cleaned_text, fmt).date()
        except ValueError:
            continue
    return None


def _normalize_time(text: Optional[str]) -> Optional[time]:
    """Пытается распарсить время из строки, игнорируя дату при наличии."""
    if not text:
        return None
    # Ищем паттерн времени HH:MM:SS или HH:MM
    match = re.search(r"\b(\d{2}:\d{2}(?::\d{2})?)\b", text)
    if match:
        cleaned_text = match.group(1)
    else:
        cleaned_text = re.sub(r"[^\d:]", "", text).strip()
        
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(cleaned_text, fmt).time()
        except ValueError:
            continue
    return None


def _normalize_name(text: Optional[str]) -> Optional[str]:
    """Очищает строку имени от лишних пробелов и символов новой строки."""
    if not text:
        return None
    return text.strip()


def parse_png_file(path: Path) -> Tuple[PngData, Dict[str, str]]:
    """
    Извлекает структурированные данные из одного PNG-файла отчета.

    Открывает изображение, нарезает его на области согласно LAYOUT,
    распознает текст в каждой области и нормализует его.

    Args:
        path: Путь к PNG-файлу.

    Returns:
        Кортеж из двух элементов:
        1. Объект PngData с нормализованными данными.
        2. Словарь с "сырыми" результатами OCR для каждого поля.
    """
    if not path.is_file():
        raise FileNotFoundError(f"PNG-файл не найден: {path}")

    image = Image.open(path)
    img_width, img_height = image.size

    raw_data: Dict[str, str] = {}

    for region_name, bbox in LAYOUT.items():
        # Пересчет относительных координат в абсолютные
        abs_box = (
            int(bbox.x1 * img_width),
            int(bbox.y1 * img_height),
            int(bbox.x2 * img_width),
            int(bbox.y2 * img_height),
        )
        cropped_image = image.crop(abs_box)

        # Применяем соответствующую стратегию предобработки
        processed_crop: Image.Image

        if region_name in ["was_born", "name"]:
            processed_crop = _preprocess_for_name(cropped_image)
        elif region_name in ["hr", "ef", "edv", "esv"]:
            processed_crop = _preprocess_for_numeric(cropped_image)
        else:  # time
            processed_crop = _preprocess_for_numeric(cropped_image)

        try:
            reader = _get_ocr_reader()
            img_np = np.array(processed_crop.convert("RGB"))
            result = reader.ocr(img_np)
            
            text_parts = []
            if result and isinstance(result, list) and len(result) > 0:
                res_dict = result[0]
                if isinstance(res_dict, dict) and 'rec_texts' in res_dict:
                    text_parts = res_dict['rec_texts']
            text = " ".join(text_parts)
            raw_data[region_name] = text
        except Exception as e:
            import traceback
            traceback.print_exc()
            raw_data[region_name] = ""

    # Нормализация и сборка итогового объекта
    normalized_data = PngData(
        name=_normalize_name(raw_data.get("name")),
        was_born=_normalize_date(raw_data.get("was_born")),
        time=_normalize_time(raw_data.get("time")),
        hr=_normalize_float(raw_data.get("hr")),
        ef=_normalize_float(raw_data.get("ef")),
        edv=_normalize_float(raw_data.get("edv")),
        esv=_normalize_float(raw_data.get("esv")),
    )

    return normalized_data, raw_data