import os
# Отключаем oneDNN (MKLDNN) во фреймворке PaddlePaddle для стабильной работы на CPU без падений
os.environ['PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT'] = '0'

import re
from datetime import date, datetime, time
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageOps

# --- Инициализация TextRecognition (без детектора) ---
_OCR_READER = None

def _get_ocr_reader():
    global _OCR_READER
    if _OCR_READER is None:
        import paddle
        paddle.set_flags({'FLAGS_use_onednn': False})
        from paddleocr import TextRecognition
        # Инициализируем только TextRecognition модель распознавания текста (без детектора)
        # Это значительно ускоряет работу и повышает стабильность на CPU
        _OCR_READER = TextRecognition(model_name="eslav_PP-OCRv5_mobile_rec")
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


def _get_tight_crop(img: Image.Image) -> Image.Image:
    """Обрезает белые поля вокруг текста, оставляя только значащие пиксели, для нормального aspect ratio."""
    gray = img.convert("L")
    # Инвертируем, чтобы фон стал черным (0), а текст белым (>0) для getbbox
    inverted = ImageOps.invert(gray)
    bbox = inverted.getbbox()
    if bbox:
        tight = img.crop(bbox)
        # Добавляем небольшие белые поля по бокам, чтобы OCR лучше видел крайние буквы
        return ImageOps.expand(tight, border=8, fill="white")
    return img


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
    вызывает прямую модель распознавания текста (TextRecognition) для
    каждой области (разрезая двухстрочное поле времени пополам) и нормализует результаты.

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

    fields_order = ["name", "was_born", "time", "hr", "ef", "edv", "esv"]
    raw_data: Dict[str, str] = {f: "" for f in fields_order}

    try:
        reader = _get_ocr_reader()

        for field in fields_order:
            bbox = LAYOUT[field]
            x1 = int(bbox.x1 * img_width)
            y1 = int(bbox.y1 * img_height)
            x2 = int(bbox.x2 * img_width)
            y2 = int(bbox.y2 * img_height)

            if field == "time":
                # Поле времени содержит две строки: дата сверху и время снизу
                # Разрезаем его строго пополам по высоте для стабильного посимвольного распознавания
                y_mid = y1 + (y2 - y1) // 2
                
                crop_date = image.crop((x1, y1, x2, y_mid))
                crop_clock = image.crop((x1, y_mid, x2, y2))
                
                proc_date = _preprocess_for_numeric(crop_date)
                proc_clock = _preprocess_for_numeric(crop_clock)
                
                tight_date = _get_tight_crop(proc_date)
                tight_clock = _get_tight_crop(proc_clock)
                
                np_date = np.array(tight_date.convert("RGB"))
                np_clock = np.array(tight_clock.convert("RGB"))
                
                res_date = list(reader.predict(np_date))
                res_clock = list(reader.predict(np_clock))
                
                txt_date = res_date[0]['rec_text'] if res_date else ""
                txt_clock = res_clock[0]['rec_text'] if res_clock else ""
                raw_data[field] = f"{txt_date} {txt_clock}".strip()
            else:
                cropped_image = image.crop((x1, y1, x2, y2))

                if field in ["was_born", "name"]:
                    processed_crop = _preprocess_for_name(cropped_image)
                else:
                    processed_crop = _preprocess_for_numeric(cropped_image)

                tight_crop = _get_tight_crop(processed_crop)
                img_np = np.array(tight_crop.convert("RGB"))
                
                res = list(reader.predict(img_np))
                raw_data[field] = res[0]['rec_text'] if res else ""

    except Exception as e:
        import traceback
        traceback.print_exc()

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