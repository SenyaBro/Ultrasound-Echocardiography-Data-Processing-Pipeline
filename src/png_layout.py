from pydantic import BaseModel


class BBox(BaseModel):
    """
    Модель для хранения относительных координат ограничивающего прямоугольника (bounding box).
    Координаты нормализованы в диапазоне от 0.0 до 1.0.
    """
    x1: float
    y1: float
    x2: float
    y2: float


# Базовое разрешение изображения, на котором производилась разметка.
# Используется для перевода абсолютных пиксельных координат в относительные.
BASE_WIDTH = 1024
BASE_HEIGHT = 768


def _rel(x: int, y: int, w: int, h: int) -> BBox:
    """Вспомогательная функция для конвертации (x, y, width, height) в относительные (x1, y1, x2, y2)."""
    return BBox(
        x1=x / BASE_WIDTH,
        y1=y / BASE_HEIGHT,
        x2=(x + w) / BASE_WIDTH,
        y2=(y + h) / BASE_HEIGHT,
    )


# --- Конфигурация разметки (Layout) ---
# Словарь, сопоставляющий имя поля с его относительными координатами на изображении.
LAYOUT = {
    # Координаты из makesense.ai: x, y, width, height
    "name": _rel(x=391, y=0, w=280, h=19),
    "was_born": _rel(x=671, y=0, w=118, h=38),
    "time": _rel(x=925, y=0, w=99, h=38),
    "hr": _rel(x=919, y=509, w=90, h=21),
    "ef": _rel(x=922, y=535, w=67, h=21),
    "edv": _rel(x=922, y=557, w=77, h=22),
    "esv": _rel(x=918, y=582, w=74, h=25),
}