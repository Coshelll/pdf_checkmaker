# 🧾 PDF-Чекмейкер v2.0

**Универсальный генератор PDF-документов** из HTML-шаблонов и данных (CSV/JSON).

Поддерживает: **счета, сертификаты, акты, накладные** и любые другие документы.

---

## 🚀 Возможности

- 📄 Генерация PDF из HTML-шаблонов
- 📊 Поддержка данных в форматах **CSV** и **JSON**
- 🧩 Автоматическая группировка товаров по ID (для CSV с позициями)
- 🎯 Автоопределение типа документа по имени шаблона
- 🔍 Фильтрация шаблонов под тип данных
- 📋 Выбор конкретного документа по ID
- 📂 Автоматическое открытие PDF после генерации
- 🌐 Поддержка кириллицы (шрифты DejaVu Sans)
- 🪟 Работает на **Windows, macOS, Linux**

---

## 📁 Поддерживаемые типы документов

| Тип | Шаблон | Данные | ID-поле |
|-----|--------|--------|---------|
| 📄 Счёт | `invoice_*.html` | `invoices.csv` / `.json` | `invoice_id` |
| 🎓 Сертификат | `certificate_*.html` | `certificates.json` | `certificate_id` |
| 📋 Акт | `act_*.html` | `acts.csv` / `.json` | `act_id` |
| 🚚 Накладная | `delivery_*.html` | `delivery.csv` / `.json` | `delivery_id` |

---

## 🛠️ Установка

### 1. Клонировать или скачать проект

```bash
git clone <your-repo-url>
cd pdf_checkmaker
2. Создать виртуальное окружение
bash
python -m venv venv
3. Активировать виртуальное окружение
Windows:
bash
venv\Scripts\activate
macOS / Linux:
bash
source venv/bin/activate
4. Установить зависимости
bash
pip install -r requirements.txt
5. Установить системные зависимости (только Windows)
Для работы WeasyPrint на Windows требуется установить GTK3:
1.	Перейдите по ссылке:
https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases
2.	Скачайте последний .exe файл
3.	Установите (всё по умолчанию, нажимайте Next)
________________________________________
🚀 Запуск
Без подавления предупреждений:
bash
python pdf_generator.py
С подавлением предупреждений GLib-GIO (Windows):
PowerShell:
bash
python pdf_generator.py 2>$null
CMD / bat:
bash
python pdf_generator.py 2>nul
Или используйте готовый run.bat:
bash
.\run.bat
________________________________________
📝 Как пользоваться
1.	Положите данные в папку /data:
o	invoices.csv — счета
o	certificates.json — сертификаты
o	acts.csv — акты
o	delivery.csv — накладные
2.	Положите шаблоны в папку /templates:
o	invoice_template.html
o	certificate_template.html
o	act_template.html
o	delivery_template.html
3.	Запустите скрипт и следуйте инструкциям в консоли:
o	Выберите файл с данными
o	Выберите HTML-шаблон
o	Введите ID документа
4.	Готово! PDF автоматически сохранится в /output и откроется.
________________________________________
📂 Структура проекта
text
pdf_checkmaker/
├── pdf_generator.py          # Главный скрипт
├── requirements.txt          # Зависимости
├── run.bat                   # Запуск на Windows (подавляет предупреждения)
├── data/                     # Файлы с данными
│   ├── invoices.csv
│   ├── certificates.json
│   ├── acts.csv
│   └── delivery.csv
├── templates/                # HTML-шаблоны
│   ├── invoice_template.html
│   ├── certificate_template.html
│   ├── act_template.html
│   └── delivery_template.html
├── output/                   # Сгенерированные PDF (создаётся автоматически)
└── README.md                 # Этот файл
________________________________________
📄 Примеры данных
invoices.csv (Счёт)
csv
invoice_id,customer_name,date,product,quantity,price
INV-001,ООО "Ромашка",2026-06-16,Ноутбук Lenovo,2,45000
INV-002,ИП Иванов,2026-06-16,Мышь Logitech,5,1500
certificates.json (Сертификат)
json
[
    {
        "certificate_id": "CERT-001",
        "recipient_name": "Иван Петров",
        "topic": "Python-разработка",
        "description": "Успешно завершил курс с отличием",
        "date": "2026-06-16"
    }
]
acts.csv (Акт)
csv
act_id,customer_name,contractor_name,basis,date,work_name,unit,quantity,price
ACT-001,ООО "Ромашка",ИП Иванов,Договор №123,2026-06-16,Разработка сайта,шт,1,50000
delivery.csv (Накладная)
csv
delivery_id,date,supplier,buyer,basis,delivery_date,product,sku,quantity,unit,price
DEL-001,2026-06-16,ООО "МегаТрейд",ИП Смирнов,Договор №789,2026-06-20,Ноутбук Lenovo,LE-123,5,шт,45000
________________________________________
🎨 Создание своих шаблонов
Используйте Jinja2 синтаксис для подстановки данных:
html
<h1>Счёт № {{ invoice_id }}</h1>
<p>Клиент: {{ customer_name }}</p>

<table>
    {% for item in items %}
    <tr>
        <td>{{ loop.index }}</td>
        <td>{{ item.product }}</td>
        <td>{{ item.quantity }}</td>
        <td>{{ item.price }} ₽</td>
        <td>{{ item.total }} ₽</td>
    </tr>
    {% endfor %}
</table>

<p>Итого: {{ total }} ₽</p>
________________________________________
⚠️ Решение проблем
Проблема	Решение
ModuleNotFoundError: No module named 'jinja2'	Установите: pip install jinja2
Предупреждение GLib-GIO-WARNING	Запускайте через run.bat или python pdf_generator.py 2>$null
Ошибка ModuleNotFoundError: No module named 'weasyprint'	Установите GTK3 и pip install weasyprint
Некорректное отображение кириллицы	Проверьте, что в шаблоне указан шрифт DejaVu Sans
Дублирующиеся ID в накладной	Используйте формат с группировкой товаров по ID (поддерживается автоматически)
________________________________________
🔮 Идеи для развития
•	GUI-интерфейс (Tkinter)
•	Telegram-бот для генерации PDF
•	Экспорт в DOCX / ODT
•	Поддержка Excel (XLSX)
•	Отправка PDF на email
•	Массовая генерация всех документов
________________________________________
📄 Лицензия
MIT — делайте с кодом что хотите 😄
________________________________________
👨‍💻 Автор
Создано в рамках курса вайб-кодинга.
________________________________________
⭐ Если проект помог — поставьте звёздочку на GitHub!
text

---

## 📁 Дополнительно — `run.bat`

```batch
@echo off
chcp 65001 >nul
python pdf_generator.py 2>nul
pause
________________________________________
📁 requirements.txt
txt
weasyprint
pandas
jinja2
