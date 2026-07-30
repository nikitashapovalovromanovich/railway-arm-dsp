# Глобальные переменные 
root = None
elements = []
active_animations = {}
sections = []
deleted_elements = []

# Ссылка на UIManager для доступа из других модулей
_ui_manager_ref = None

# Позиции для новых элементов
next_arrow_pos = {"x": 200, "y": 200}
next_path_pos = {"x": 800, "y": 500}
next_signal_pos = {"x": 1000, "y": 200}
next_station_pos = {"x": 500, "y": 300}
next_buffer_pos = {"x": 700, "y": 400}
next_text_pos = {"x": 600, "y": 200}
next_clock_pos = {"x": 100, "y": 100}

# Настройки
GRID_SPACING = 80
DEFAULT_ARROW_LENGTH = 50
DEFAULT_ARROW_WIDTH = 8
DEFAULT_PATH_LENGTH = 150

# Цвета для переключения
COLOR_CYCLE = ["black", "red", "yellow"]

# Таблица визуальных смещений по классам 
VISUAL_OFFSETS = {}