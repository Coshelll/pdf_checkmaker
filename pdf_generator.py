#!/usr/bin/env python3
"""
PDF-Чекмейкер v2.0 — Универсальный генератор документов
Поддерживает: счета, сертификаты, акты, накладные
"""

import os
import sys
import warnings

# === ПОЛНОЕ ПОДАВЛЕНИЕ ПРЕДУПРЕЖДЕНИЙ GLIB-GIO ===
# Эти переменные должны быть установлены ДО импорта gi/weasyprint
os.environ['GIO_USE_VFS'] = 'local'
os.environ['GIO_USE_VOLUME_MONITOR'] = 'unix'
os.environ['GIO_MODULE_DIR'] = ''  # Отключаем модули GIO
os.environ['GSETTINGS_BACKEND'] = 'memory'
os.environ['GIO_EXTRA_MODULES'] = ''
os.environ['XDG_DATA_DIRS'] = '/nonexistent'
os.environ['XDG_CONFIG_DIRS'] = '/nonexistent'

# Подавляем предупреждения Python
warnings.filterwarnings("ignore", category=UserWarning)

# === ПЕРЕХВАТ stderr (на случай, если что-то просочится) ===
class DevNull:
    def write(self, msg):
        if 'GLib-GIO' not in msg:
            sys.__stderr__.write(msg)
    def flush(self):
        sys.__stderr__.flush()

sys.stderr = DevNull()

import json
import subprocess
import platform
from pathlib import Path

import pandas as pd
from weasyprint import HTML, CSS
from jinja2 import Template

# ==================== НАСТРОЙКИ ====================
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "output"

# Создаём папки, если их нет
for dir_path in [DATA_DIR, TEMPLATES_DIR, OUTPUT_DIR]:
    dir_path.mkdir(exist_ok=True)


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================
def get_data_files():
    """Получить список всех CSV и JSON файлов в папке /data"""
    files = []
    for ext in ["*.csv", "*.json"]:
        files.extend(DATA_DIR.glob(ext))
    return sorted(files)


def get_template_files():
    """Получить список всех HTML-файлов в папке /templates"""
    return sorted(TEMPLATES_DIR.glob("*.html"))


def load_data(file_path):
    """Загрузить данные из CSV или JSON, группируя товары по ID"""
    file_path = Path(file_path)
    ext = file_path.suffix.lower()

    if ext == ".csv":
        df = pd.read_csv(file_path)
        
        # Проверяем, есть ли поля с товарами
        item_fields = ['product', 'work_name', 'наименование', 'sku', 'артикул']
        has_items = any(field in df.columns for field in item_fields)
        
        if has_items:
            # Ищем поле ID
            id_fields = ['invoice_id', 'act_id', 'delivery_id', 'id']
            id_field = None
            for field in id_fields:
                if field in df.columns:
                    id_field = field
                    break
            
            if id_field:
                # Группируем по ID
                grouped = []
                for doc_id in df[id_field].unique():
                    rows = df[df[id_field] == doc_id]
                    first_row = rows.iloc[0].to_dict()
                    
                    # Собираем товары
                    items = []
                    for _, row in rows.iterrows():
                        item = {}
                        for col in df.columns:
                            if col not in [id_field, 'date', 'customer_name', 'supplier', 'buyer', 
                                           'basis', 'delivery_date', 'contractor_name', 'customer']:
                                try:
                                    val = row[col]
                                    if pd.isna(val):
                                        val = ''
                                    item[col] = val
                                except:
                                    item[col] = str(row[col])
                        # Добавляем total
                        if 'price' in row and 'quantity' in row:
                            try:
                                item['total'] = float(row['price']) * float(row['quantity'])
                            except:
                                item['total'] = 0
                        items.append(item)
                    
                    record = dict(first_row)
                    record['items'] = items
                    grouped.append(record)
                
                return grouped
        
        return df.to_dict(orient="records")
    
    elif ext == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        raise ValueError(f"Неподдерживаемый формат: {ext}")


def get_document_ids(data):
    """Получить список уникальных ID документов"""
    if isinstance(data, list) and len(data) > 0:
        if isinstance(data[0], dict):
            id_fields = ["invoice_id", "certificate_id", "act_id", "delivery_id", "id", "номер"]
            for key in id_fields:
                if key in data[0]:
                    ids = [str(item.get(key, i+1)) for i, item in enumerate(data)]
                    seen = set()
                    unique_ids = []
                    for id_val in ids:
                        if id_val not in seen:
                            seen.add(id_val)
                            unique_ids.append(id_val)
                    return unique_ids
            return [str(i+1) for i in range(len(data))]
    return []


def get_matching_templates(data_file, all_templates):
    """Возвращает только те шаблоны, которые подходят к данным"""
    data_name = data_file.name.lower()
    matching = []
    
    for template in all_templates:
        template_name = template.name.lower()
        
        if 'certificate' in data_name and 'certificate' in template_name:
            matching.append(template)
        elif 'invoice' in data_name and 'invoice' in template_name:
            matching.append(template)
        elif 'act' in data_name and 'act' in template_name:
            matching.append(template)
        elif 'delivery' in data_name and 'delivery' in template_name:
            matching.append(template)
    
    if not matching:
        return all_templates
    return matching


def detect_document_type(template_name):
    """Определяет тип документа по имени шаблона"""
    template_name = template_name.lower()
    if "invoice" in template_name or "счет" in template_name or "счёт" in template_name:
        return "invoice"
    elif "certificate" in template_name or "сертификат" in template_name:
        return "certificate"
    elif "act" in template_name or "акт" in template_name:
        return "act"
    elif "delivery" in template_name or "накладная" in template_name:
        return "delivery"
    else:
        return "other"


def render_html(template_path, data, doc_id):
    """Рендеринг HTML из шаблона и данных для конкретного документа"""
    with open(template_path, "r", encoding="utf-8") as f:
        template_content = f.read()

    doc_type = detect_document_type(template_path.name)
    
    if isinstance(data, list):
        record = None
        for item in data:
            id_fields = ["invoice_id", "certificate_id", "act_id", "delivery_id", "id"]
            for field in id_fields:
                if field in item and str(item[field]) == str(doc_id):
                    record = item
                    break
            if record:
                break
        
        if not record:
            try:
                idx = int(doc_id) - 1
                if 0 <= idx < len(data):
                    record = data[idx]
                else:
                    raise ValueError(f"Запись с ID {doc_id} не найдена")
            except ValueError:
                raise ValueError(f"Запись с ID {doc_id} не найдена")
    else:
        raise ValueError("Данные должны быть списком словарей")

    # === ОБРАБОТКА РАЗНЫХ ТИПОВ ДОКУМЕНТОВ ===
    
    if doc_type == "invoice":
        items = record.get("items", [])
        if not items:
            product = record.get("product", record.get("наименование", ""))
            quantity = record.get("quantity", record.get("количество", 1))
            price = record.get("price", record.get("цена", 0))
            if product:
                items = [{
                    "product": str(product),
                    "quantity": int(quantity),
                    "price": float(price),
                    "total": int(quantity) * float(price)
                }]
        total = sum(item.get("total", 0) for item in items)
        context = {
            "invoice_id": doc_id,
            "customer_name": record.get("customer_name", record.get("customer", "Клиент")),
            "date": record.get("date", record.get("дата", "2026-06-16")),
            "items": items,
            "total": total,
            **record
        }
    
    elif doc_type == "certificate":
        context = {
            "certificate_id": doc_id,
            "recipient_name": record.get("recipient_name", record.get("name", "Участник")),
            "topic": record.get("topic", record.get("theme", "Курс")),
            "description": record.get("description", record.get("desc", "Успешно завершил обучение")),
            "date": record.get("date", record.get("дата", "2026-06-16")),
            **record
        }
    
    elif doc_type == "act":
        items = record.get("items", [])
        if not items:
            work_name = record.get("work_name", record.get("наименование", ""))
            quantity = record.get("quantity", record.get("количество", 1))
            price = record.get("price", record.get("цена", 0))
            if work_name:
                items = [{
                    "work_name": str(work_name),
                    "unit": record.get("unit", "шт"),
                    "quantity": int(quantity),
                    "price": float(price),
                    "total": int(quantity) * float(price)
                }]
        total = sum(item.get("total", 0) for item in items)
        context = {
            "act_id": doc_id,
            "customer_name": record.get("customer_name", record.get("customer", "Заказчик")),
            "contractor_name": record.get("contractor_name", record.get("contractor", "Исполнитель")),
            "basis": record.get("basis", "Договор"),
            "date": record.get("date", record.get("дата", "2026-06-16")),
            "items": items,
            "total": total,
            **record
        }
    
    elif doc_type == "delivery":
        items = record.get("items", [])
        if not items:
            product = record.get("product", record.get("наименование", ""))
            sku = record.get("sku", record.get("артикул", ""))
            quantity = record.get("quantity", record.get("количество", 1))
            price = record.get("price", record.get("цена", 0))
            if product:
                items = [{
                    "product": str(product),
                    "sku": str(sku),
                    "unit": record.get("unit", "шт"),
                    "quantity": int(quantity),
                    "price": float(price),
                    "total": int(quantity) * float(price)
                }]
        total = sum(item.get("total", 0) for item in items)
        context = {
            "delivery_id": doc_id,
            "supplier": record.get("supplier", record.get("поставщик", "Поставщик")),
            "buyer": record.get("buyer", record.get("покупатель", "Покупатель")),
            "basis": record.get("basis", "Договор"),
            "date": record.get("date", record.get("дата", "2026-06-16")),
            "delivery_date": record.get("delivery_date", record.get("срок_доставки", "2026-06-30")),
            "items": items,
            "total": total,
            "vat": record.get("vat", record.get("ндс", 20)),
            **record
        }
    
    else:
        context = {
            "id": doc_id,
            "date": record.get("date", "2026-06-16"),
            **record
        }

    template = Template(template_content)
    html_content = template.render(**context)
    return html_content


def generate_pdf(html_content, output_path):
    """Генерация PDF из HTML"""
    css = CSS(string='''
        @page {
            size: A4;
            margin: 2cm;
        }
        body {
            font-family: 'DejaVu Sans', 'Arial', 'Helvetica', sans-serif;
        }
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th, td {
            padding: 8px;
            text-align: left;
            border: 1px solid #ddd;
        }
        th {
            background-color: #f2f2f2;
        }
    ''')

    HTML(string=html_content).write_pdf(output_path, stylesheets=[css])


def open_pdf(file_path):
    """Открыть PDF в системной программе"""
    file_path = str(file_path)
    system = platform.system()

    try:
        if system == "Windows":
            os.startfile(file_path)
        elif system == "Darwin":
            subprocess.run(["open", file_path])
        else:
            subprocess.run(["xdg-open", file_path])
        return True
    except Exception as e:
        print(f"⚠️ Не удалось открыть PDF: {e}")
        return False


def print_menu(items, title="Доступные варианты"):
    """Вывод меню с нумерацией"""
    print(f"\n📋 {title}:")
    print("-" * 50)
    for i, item in enumerate(items, 1):
        name = item.name if hasattr(item, 'name') else str(item)
        print(f"  {i}. {name}")
    print("-" * 50)


def get_user_choice(items, prompt="Выберите номер: "):
    """Получить выбор пользователя из списка"""
    if not items:
        print("❌ Нет доступных файлов!")
        return None

    print_menu(items)

    while True:
        try:
            choice = input(prompt).strip()
            idx = int(choice) - 1
            if 0 <= idx < len(items):
                return items[idx]
            else:
                print(f"❌ Введите число от 1 до {len(items)}")
        except ValueError:
            print(f"❌ Введите число от 1 до {len(items)}")


# ==================== ОСНОВНАЯ ФУНКЦИЯ ====================
def run():
    """Основная логика CLI-приложения"""
    print("\n" + "=" * 60)
    print("🧾 PDF-ЧЕКМЕЙКЕР v2.0 (Универсальный)")
    print("=" * 60)

    data_files = get_data_files()
    if not data_files:
        print("\n❌ Нет файлов с данными в папке /data/")
        print("📌 Поместите CSV или JSON файл в папку data/")
        return

    selected_data = get_user_choice(data_files, "Выберите файл с данными: ")
    if not selected_data:
        return

    print(f"✅ Выбран: {selected_data.name}")

    try:
        data = load_data(selected_data)
        print(f"✅ Загружено записей: {len(data)}")
    except Exception as e:
        print(f"❌ Ошибка загрузки данных: {e}")
        return

    template_files = get_template_files()
    if not template_files:
        print("\n❌ Нет HTML-шаблонов в папке /templates/")
        return

    matching_templates = get_matching_templates(selected_data, template_files)
    if matching_templates and len(matching_templates) < len(template_files):
        template_files = matching_templates
        print(f"🔍 Показаны только шаблоны, подходящие к данным")

    selected_template = get_user_choice(template_files, "Выберите HTML-шаблон: ")
    if not selected_template:
        return

    doc_type = detect_document_type(selected_template.name)
    doc_type_names = {
        "invoice": "📄 Счёт",
        "certificate": "🎓 Сертификат",
        "act": "📋 Акт",
        "delivery": "🚚 Накладная",
        "other": "📄 Документ"
    }
    print(f"✅ Выбран: {selected_template.name} ({doc_type_names.get(doc_type, 'Документ')})")

    doc_ids = get_document_ids(data)
    if not doc_ids:
        print("❌ Не удалось найти ID документов в данных")
        return

    print_menu(doc_ids, "Доступные документы (ID)")
    selected_id = input("Введите ID документа или номер: ").strip()

    if selected_id not in doc_ids:
        matches = [id for id in doc_ids if selected_id in id]
        if len(matches) == 1:
            selected_id = matches[0]
        elif len(matches) > 1:
            print(f"Найдено несколько совпадений: {', '.join(matches)}")
            selected_id = input("Уточните ID: ").strip()
            if selected_id not in doc_ids:
                print("❌ ID не найден")
                return
        else:
            print("❌ ID не найден")
            return

    print(f"✅ Выбран документ: {selected_id}")

    try:
        print("\n⏳ Генерация PDF...")
        html_content = render_html(selected_template, data, selected_id)

        output_filename = f"{selected_id}_{selected_template.stem}.pdf"
        output_path = OUTPUT_DIR / output_filename

        generate_pdf(html_content, output_path)
        print(f"✅ PDF сохранён: {output_path}")

        print("📂 Открываю PDF...")
        open_pdf(output_path)

    except Exception as e:
        print(f"❌ Ошибка при генерации PDF: {e}")
        import traceback
        traceback.print_exc()
        return

    print("\n" + "=" * 60)
    print("✅ Готово!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("\n\n👋 До свидания!")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        input("Нажмите Enter для выхода...")