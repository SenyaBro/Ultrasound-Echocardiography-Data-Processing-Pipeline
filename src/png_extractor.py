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
    последовательно предобрабатывает каждую область, склеивает их в
    единый вертикальный холст, отправляет в PaddleOCR в один проход
    и сопоставляет распознанный текст с полями на основе координат.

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
    processed_crops = []
    field_y_ranges = {}
    y_offset = 0
    spacing = 30

    for field in fields_order:
        bbox = LAYOUT[field]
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
        if field in ["was_born", "name"]:
            processed_crop = _preprocess_for_name(cropped_image)
        else:
            processed_crop = _preprocess_for_numeric(cropped_image)

        # Превращаем в RGB для единообразия и вставки на цветной холст
        processed_crop = processed_crop.convert("RGB")
        processed_crops.append(processed_crop)

        w_crop, h_crop = processed_crop.size
        field_y_ranges[field] = (y_offset, y_offset + h_crop)
        y_offset += h_crop + spacing

    # Создаем холст для вертикального склеивания
    max_w = max(crop.size[0] for crop in processed_crops)
    canvas_h = y_offset - spacing
    canvas = Image.new("RGB", (max_w, canvas_h), "white")

    y_pos = 0
    for crop in processed_crops:
        canvas.paste(crop, (0, y_pos))
        y_pos += crop.size[1] + spacing

    raw_data: Dict[str, str] = {f: "" for f in fields_order}
    field_texts = {f: [] for f in fields_order}

    try:
        reader = _get_ocr_reader()
        canvas_np = np.array(canvas)
        result = reader.ocr(canvas_np)

        if result and isinstance(result, list) and len(result) > 0:
            res_dict = result[0]
            rec_texts = res_dict.get('rec_texts', [])
            dt_polys = res_dict.get('dt_polys', [])

            for text, poly in zip(rec_texts, dt_polys):
                # poly - это список/массив точек: [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
                # Находим вертикальный центр бокса
                ys = [pt[1] for pt in poly]
                y_center = sum(ys) / len(ys)

                # Ищем, в диапазон какого поля попадает y_center
                for field, (ystart, yend) in field_y_ranges.items():
                    if ystart <= y_center <= yend:
                        field_texts[field].append(text)
                        break

            for field in fields_order:
                raw_data[field] = " ".join(field_texts[field])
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