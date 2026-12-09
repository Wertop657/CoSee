# CoSee

<img src="brand/cosee-icon.svg" width="96" alt="CoSee">

## Цель проекта (Project Goal)

CoSee помогает вести личный бюджет в одном месте: записывать траты и пополнения по банковским счетам, картам и наличным, видеть историю операций и текущий остаток. Это веб-приложение на Django и SQLite.

## Как скачать и запустить

Нужен Python 3.11 или новее.

1. Скачайте проект: **Code → Download ZIP** и распакуйте архив. Или через Git:

   ```bash
   git clone https://github.com/Wertop657/CoSee.git
   ```

2. Откройте терминал в папке проекта и выполните команды.

   Windows:

   ```powershell
   py -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe manage.py migrate
   .venv\Scripts\python.exe manage.py runserver
   ```

   Linux и macOS:

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   .venv/bin/python manage.py migrate
   .venv/bin/python manage.py runserver
   ```

3. Откройте http://127.0.0.1:8000/ и зарегистрируйтесь.

## Тесты

```bash
python manage.py test budget
```
