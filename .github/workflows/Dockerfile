# Використовуємо легку версію Python
FROM python:3.9-slim

# Встановлюємо робочу директорію всередині контейнера
WORKDIR /app

# Копіюємо файл залежностей
COPY requirements.txt .

# Встановлюємо бібліотеки
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо весь код і базу даних у контейнер
COPY . .

# Створюємо папку для результатів
RUN mkdir -p output

# Команда, яка запуститься при старті контейнера
CMD ["python", "main.py"]