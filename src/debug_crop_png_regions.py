from pathlib import Path
from PIL import Image

# Импортируем конфигурацию разметки из соседнего файла
from src.png_layout import LAYOUT


def main():
    """
    Отладочный скрипт для визуальной проверки разметки PNG-отчета.

    1. Открывает один заданный PNG-файл.
    2. Загружает конфигурацию разметки.
    3. Для каждой области в разметке:
       - Пересчитывает относительные координаты в абсолютные пиксели.
       - Вырезает (кропит) эту область из изображения.
       - Сохраняет вырезанную область в отдельный файл.
    4. Все вырезанные файлы сохраняются в папку `debug_crops`.
    """
    # --- Конфигурация ---
    input_png_path = Path(
        r"data/2026-03-24 033702 Multi.png"
    )
    # Папка для сохранения вырезанных изображений
    output_dir = Path("debug_crops")

    print(f"--- Запуск отладочной нарезки для файла: ---\n{input_png_path}\n")

    if not input_png_path.exists():
        print(f"\u274c ОШИБКА: Исходный PNG-файл не найден. Проверьте путь.")
        return

    # Открываем изображение с помощью Pillow
    image = Image.open(input_png_path)
    img_width, img_height = image.size

    # Создаем подпапку для вырезанных изображений с именем исходного файла
    image_output_dir = output_dir / input_png_path.stem
    image_output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Сохраняю вырезанные области в: {image_output_dir.resolve()}\n")

    # Проходим по всем областям, описанным в LAYOUT
    for region_name, bbox in LAYOUT.items():
        # Переводим относительные координаты (0.0-1.0) в абсолютные пиксели
        abs_box = (
            int(bbox.x1 * img_width),
            int(bbox.y1 * img_height),
            int(bbox.x2 * img_width),
            int(bbox.y2 * img_height),
        )

        # Вырезаем область из основного изображения
        cropped_image = image.crop(abs_box)

        # Сохраняем вырезанный фрагмент
        cropped_image.save(image_output_dir / f"{region_name}.png")
        print(f"  \u2713 {region_name}.png - сохранен")


if __name__ == "__main__":
    main()