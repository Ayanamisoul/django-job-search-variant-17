# Сервис поиска работы

Курсовая работа по Django и Django REST Framework. Вариант 17, целевая оценка «5».

- [Отчёт по пунктам 1–17 (PDF)](output/pdf/report.pdf)
- [Примеры выгрузок XLSX](output/excel)
- [Вопросы к защите](DEFENSE.md)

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

Каталог доступен по адресу [http://127.0.0.1:8000/](http://127.0.0.1:8000/). При старте Compose применяет миграции. SQLite хранится в именованном томе `jobsearch_data`. Команда `docker compose stop` останавливает сервис без удаления контейнера и данных. Порт хоста можно поменять через переменную окружения `JOBSEARCH_PORT`.

## Каталог в браузере

На [главной странице](http://127.0.0.1:8000/) доступны поиск по должности, фильтры по компании, формату, зарплате, опыту и статусу, а также сортировка по зарплате. Чтобы откликнуться, откройте карточку, [войдите](http://127.0.0.1:8000/login/) и отправьте сопроводительное письмо. В разделе [«Мои отклики»](http://127.0.0.1:8000/applications/) можно посмотреть и отозвать свои отклики.

Формы сайта используют те же учётные записи и бизнес-правила, что и REST API. Для ручной проверки JSON откройте [API вакансий](http://127.0.0.1:8000/api/vacancies/).

## Проверки

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m pylint jobsearch jobs manage.py
```

Линтер проверяет конфигурацию проекта, весь Python-код приложения, команды, тесты и `manage.py`. Исключены только сгенерированные миграции. Плагин `pylint-django` использует настройки проекта. Порог — 9,0/10. Лимит наследования учитывает стандартные классы DRF. Два декларативных класса `Meta` экспортных ресурсов и унаследованные абстрактные битовые операции поискового lookup имеют точечные исключения.

Для тестов в контейнере выполните `docker compose exec web python manage.py test`. Тесты используют отдельную временную базу.

## Как войти и проверить API

После `seed_demo` в пустой базе есть 3 компании, 11 вакансий и по одному отклику двух соискателей. Команда печатает актуальные ID. Примеры ниже используют ID чистой базы.

Откройте [форму входа DRF](http://127.0.0.1:8000/api-auth/login/?next=/api/applications/). Соискатели — `anna` и `boris`. Пароль новых демонстрационных аккаунтов — `JobSearchDemo17!`. Для работы в [админке](http://127.0.0.1:8000/admin/) войдите под пользователем, которого создала команда `createsuperuser`.

На странице личных откликов под Анной выберите вкладку **Raw data**, тип `application/json` и отправьте:

```http
POST /api/applications/
Content-Type: application/json

{"vacancy": 1, "cover_letter": "Готов обсудить проект"}
```

Ответ **201 Created** содержит новый ID отклика, `vacancy: 1` и ID Анны в поле `owner`. Повтор этого POST даёт **400 Bad Request**:

```json
{"vacancy": ["Вы уже откликнулись на эту вакансию."]}
```

Для второго способа создания откройте `/api/vacancies/7/create-applications/` и отправьте JSON `{"cover_letter":"Готов обсудить проект"}` через вкладку **Raw data**. Ответ **201** связывает отклик с вакансией №7 из адреса. У двух вакансий одинаковая должность «Аналитик».

Для удаления подставьте ID **отклика** из своего списка в `DELETE /api/applications/{id}/`. Свой отклик удаляется с ответом 204, чужой ID даёт 404. При запросах через браузер формы DRF отправляют CSRF-токен. При ручном отправлении используйте cookie сессии и заголовок `X-CSRFToken` с токеном из cookie `csrftoken`.

| Метод и путь | Что проверить |
|---|---|
| GET `/api/vacancies/`, `/api/vacancies/?page=2` | 10 и 1 вакансия. |
| GET `/api/vacancies/7/`, `/api/vacancies/999/` | 200 и 404. |
| GET `/api/vacancies/?company=2` | №5, 6, 7, 8, 9. |
| GET `/api/vacancies/?remote=true` | №1, 3, 5, 9, 11. |
| GET `/api/vacancies/?salary_min=90000` | №1, 2, 3, 5, 7, 8, 9, 10. |
| GET `/api/vacancies/?closed=false` | №1, 2, 4, 5, 6, 7, 8, 10, 11. |
| GET `/api/vacancies/?experience_max=2` | №1, 2, 4, 5, 6, 7, 9, 10, 11. |
| GET `/api/vacancies/?company=2&remote=true` | №5, 9. |
| GET `/api/vacancies/?salary_min=999999` | 200 и пустой `results`. |
| GET `/api/vacancies/?search=аналитик` | №1, 2, 7, 9. |
| GET `/api/vacancies/remote/` | Открытые удалённые вакансии №1, 5, 11. |
| GET `/api/vacancies/company/2/` | Компания из адреса, вакансии №5, 6, 7, 8, 9. |
| GET `/api/vacancies/salary-ceiling/?salary_max=90000` | Верхний предел зарплаты, вакансии №4, 6, 11. |
| GET `/api/applications/` | Свои отклики. На исходных данных у Анны вакансия №4, у Бориса №7. Без входа 403. |

Для проверки закрытой вакансии под Анной отправьте `{"vacancy":3,"cover_letter":"Готов обсудить проект"}` на `POST /api/applications/`. Получите 400. Вакансия №3 остаётся доступной на чтение.

Для проверки опыта отправьте через сессию сотрудника с разрешением `jobs.add_vacancy` запрос `POST /api/vacancies/` с телом `{"company":2,"title":"Инженер","salary":90000,"experience_years":0}`. Ответ 201. С тем же телом и `"experience_years":-1` API возвращает 400. Выполняйте тест пагинации до создания дополнительной вакансии.

## Админка и выгрузка

При входе под администратором откройте список вакансий. Поиск `аналитик` находит четыре строки. Фильтры позволяют выбрать компанию, статус и формат работы. В карточке вакансии №7 кнопка **История** показывает изменение зарплаты с 95 000 до 105 000 ₽. В карточке «Вектор» отображаются её пять вакансий.

В списке вакансий нажмите **Экспорт**. Чтобы выгрузить каталог компании, сначала выберите «Вектор» в боковом фильтре и профиль **Каталог по текущему отбору**. Чтобы получить список для рекрутера, сбросьте фильтры и выберите **Открытые удалённые вакансии**. Формат XLSX и нужные колонки выбираются в форме. Поиск по заведомо отсутствующему названию даёт пустой файл с заголовками.

## Запросы с Q

```powershell
.\.venv\Scripts\python.exe manage.py show_queries 1 --salary-min 110000
```

Для компании «Север» результат первого запроса — `Q1: 1, 2`, второго — `Q2: 2, 4`. В Docker используйте `docker compose exec web python manage.py show_queries 1 --salary-min 110000`.
