from tempfile import TemporaryDirectory
from pathlib import Path
from team_1_rag.rag.ingestion import repository


from team_1_rag.rag.ingestion.repository import load

data = load()

print("Количество записей:", len(data))
print("Размерность векторов:", len(data[0][0]))
print("Первый текст:", data[0][1])
print("Тип чисел:", type(data[0][0][0]))

print("\nПроверка всех векторов:")

for vector, text in data:
    if len(vector) != 384:
        print("Ошибка размерности:", text)
        break
else:
    print("Все векторы имеют размерность 384")


print("\nПроверка сохранения и загрузки:")

with TemporaryDirectory() as folder:
    original_path = repository.get_database_path

    try:
        repository.get_database_path = lambda: Path(folder) / "database.txt"

        repository.save(data)
        restored_data = repository.load()

        print("Данные совпадают:", data == restored_data)

        repository.save(data)
        repeated_data = repository.load()

        print("Количество записей:", len(repeated_data))
        print("Нет новых дубликатов:", data == repeated_data)

    finally:
        repository.get_database_path = original_path

print("\nПроверка отсутствующего индекса:")

with TemporaryDirectory() as folder:
    original_path = repository.get_database_path

    try:
        repository.get_database_path = lambda: Path(folder) / "database.txt"

        try:
            repository.load()
        except FileNotFoundError as error:
            print("Ошибка обработана:", error)
        else:
            print("Тест не пройден")

    finally:
        repository.get_database_path = original_path
