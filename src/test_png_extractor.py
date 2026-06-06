from pathlib import Path

from src.png_extractor import parse_png_file


def run_test():
    """
    Выполняет тестовый запуск PNG-парсера на одном файле и печатает
    сравнение сырых и нормализованных результатов.
    """
    # Укажите путь к реальному PNG-файлу для теста
    file_path = Path(
        r"data/2026-03-24 033702 Multi.png"
    )

    print(f"--- Тестирование PNG-парсера для файла: ---\n{file_path}\n")

    if not file_path.exists():
        print(f"\u274c ОШИБКА: Файл не найден. Проверьте правильность пути.")
        return

    try:
        # 4. Вызываем парсер, который теперь возвращает два значения
        normalized_data, raw_data = parse_png_file(file_path)

        print("\u2705 Парсинг PNG успешно завершен!\n")

        # Преобразуем Pydantic модель в словарь для удобного доступа
        normalized_dict = normalized_data.model_dump()

        for key in raw_data:
            print(f"Поле: {key}")
            print(f"  - Сырой OCR:         '{raw_data.get(key, '').strip()}'")
            print(f"  - Нормализовано:     {normalized_dict.get(key)}")
            print("-" * 30)

    except Exception as e:
        print(f"\u274c ОШИBКА во время парсинга PNG: {e}")

if __name__ == "__main__":
    run_test()