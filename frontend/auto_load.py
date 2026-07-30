import os
import sys
import json

# Фиксированный файл для сохранения схемы
SCHEMA_FILE = "ст._Шахтерская.json"


def get_base_path():
    if getattr(sys, 'frozen', False):
        # Запуск из exe
        return sys._MEIPASS
    else:
        # Запуск из скрипта
        return os.path.dirname(os.path.abspath(__file__))


def get_schema_path():
    return os.path.join(get_base_path(), SCHEMA_FILE)


def save_schema_data(schema_data):
    # Сохраняет данные схемы в фиксированный файл
    try:
        # При сохранении используем путь в папке с exe 
        exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd()
        save_path = os.path.join(exe_dir, SCHEMA_FILE)
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(schema_data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Ошибка сохранения схемы: {e}")
        return False


def load_schema_data():
    # Загружает данные схемы из фиксированного файла
    try:
        # Сначала ищем в папке с exe
        exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd()
        exe_path = os.path.join(exe_dir, SCHEMA_FILE)
        if os.path.exists(exe_path):
            with open(exe_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # Затем ищем во временной папке PyInstaller
        base_path = get_base_path()
        default_path = os.path.join(base_path, SCHEMA_FILE)
        if os.path.exists(default_path):
            with open(default_path, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Ошибка загрузки схемы: {e}")
    return None


def get_last_schema_path():
    # Для совместимости возвращаем путь к файлу схемы
    exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd()
    exe_path = os.path.join(exe_dir, SCHEMA_FILE)
    if os.path.exists(exe_path):
        return exe_path
    
    base_path = get_base_path()
    default_path = os.path.join(base_path, SCHEMA_FILE)
    if os.path.exists(default_path):
        return default_path
    
    return ""


def save_last_schema_path(path):
    # Для совместимости ничего не делаем
    pass