# Сервис поиска работы

Курсовая работа по Django и Django REST Framework. Вариант 17, целевая оценка «5».

## Локальный запуск

Используются Python 3.14, Django 5.2.20, Django REST Framework 3.17.2 и SQLite. Команды для Windows PowerShell выполняются из корня репозитория.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Для Linux и macOS создайте окружение через `python3.14 -m venv .venv` и используйте `.venv/bin/python` вместо `.\.venv\Scripts\python.exe`.

## Запуск в Docker

Понадобится запущенный Docker Engine с Compose. Команды рассчитаны на терминал в корне проекта.

```sh
docker compose build
docker compose run --rm web python manage.py migrate --noinput
docker compose run --rm web python manage.py seed_demo
docker compose run --rm web python manage.py createsuperuser
docker compose up -d
docker compose logs web
```

Сервис доступен по адресу [http://127.0.0.1:8000/](http://127.0.0.1:8000/). При старте Compose применяет миграции. SQLite хранится в именованном томе `jobsearch_data`. Команда `docker compose down` останавливает сервис и сохраняет том. Порт хоста можно поменять через переменную окружения `JOBSEARCH_PORT`.

## Проверки

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m pylint jobsearch jobs manage.py
```

Линтер проверяет конфигурацию проекта, весь Python-код приложения, команды, тесты и `manage.py`. Исключены только сгенерированные миграции. Плагин `pylint-django` использует настройки проекта. Порог — 9,0/10. Лимит наследования учитывает стандартные классы DRF. Два декларативных класса `Meta` экспортных ресурсов и унаследованные абстрактные битовые операции поискового lookup имеют точечные исключения.

Для тестов в контейнере выполните `docker compose exec web python manage.py test`. Тесты используют отдельную временную базу.
