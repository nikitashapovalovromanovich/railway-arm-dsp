from config import VISUAL_OFFSETS
# Миксин, добавляющий возможность перетаскивания элементов на canvas
class DraggableMixin:
    
    # Флаг режима инженера (в этом режиме разрешено перемещение элементов)
    engineer_mode = False
    
    # Ссылка на выбранный элемент
    selected_element = None

    # Включает возможность перетаскивания элемента
    def enable_drag(self):
        # Если элемент принадлежит секции - перемещение запрещено
        if hasattr(self, 'section') and self.section:
            return
            
        # Получаем все id объектов canvas (линии + текст, если есть)
        ids = self.line_ids + ([self.text_id] if hasattr(self, 'text_id') and self.text_id else [])
        
        # Привязываем события правой кнопки мыши
        for item_id in ids:
            self.canvas.tag_bind(item_id, "<ButtonPress-3>", self.on_start_drag)
            self.canvas.tag_bind(item_id, "<B3-Motion>", self.on_drag_motion)
            self.canvas.tag_bind(item_id, "<ButtonRelease-3>", self.on_release_drag)

    # Отключает возможность перетаскивания элемента
    def disable_drag(self):
        ids = self.line_ids + ([self.text_id] if hasattr(self, 'text_id') and self.text_id else [])
        
        # Удаляем обработчики событий
        for item_id in ids:
            self.canvas.tag_unbind(item_id, "<ButtonPress-3>")
            self.canvas.tag_unbind(item_id, "<B3-Motion>")
            self.canvas.tag_unbind(item_id, "<ButtonRelease-3>")

    # Начало перетаскивания
    def on_start_drag(self, event):
        # Перемещение разрешено только в режиме инженера
        if not DraggableMixin.engineer_mode:
            return
        
        # Элементы секции перемещать нельзя
        if hasattr(self, 'section') and self.section:
            return
        
        # Сохраняем начальные координаты курсора
        self.drag_data = {"x": event.x, "y": event.y}

    # Движение элемента при перетаскивании
    def on_drag_motion(self, event):
        if not DraggableMixin.engineer_mode:
            return
        
        if hasattr(self, 'section') and self.section:
            return
        
        # Если нет данных начала перетаскивания - выходим
        if not hasattr(self, 'drag_data'):
            return
        
        # Вычисляем смещение курсора
        dx = event.x - self.drag_data["x"]
        dy = event.y - self.drag_data["y"]
        
        # Перемещаем элемент
        self.move_by(dx, dy)
        
        # Обновляем позицию курсора
        self.drag_data = {"x": event.x, "y": event.y}

    # Завершение перетаскивания
    def on_release_drag(self, event):
        pass

    def move_by(self, dx, dy):
        # Перемещает элемент на указанное смещение
        self.x += dx
        self.y += dy
        
        # Перемещаем графические линии на canvas
        for line_id in self.line_ids:
            self.canvas.move(line_id, dx, dy)
        
        # Перемещаем текст, если он есть и если он НЕ имеет фиксированных координат
        if hasattr(self, "text_id") and self.text_id:
            # Проверяем, есть ли у элемента отдельные координаты для текста
            if hasattr(self, "text_x") and hasattr(self, "text_y"):
                # Если координаты текста заданы явно, обновляем их
                if self.text_x is not None and self.text_y is not None:
                    self.text_x += dx
                    self.text_y += dy
            self.canvas.move(self.text_id, dx, dy)

    # Возвращает визуальный центр элемента с учётом смещения
    def get_visual_center(self):
        offset_x = VISUAL_OFFSETS.get(self.__class__, 0)
        return (self.x + offset_x, self.y)
    
    # Сериализация объекта в словарь (например для сохранения схемы)
    def to_dict(self):
        base_dict = {
            "class_name": self.__class__.__name__,  # имя класса элемента
            "x": self.x,  # координата X
            "y": self.y,  # координата Y
            "length": self.length,  # длина элемента
            "width": self.width,  # ширина элемента
            "outline_color": self.outline_color,  # цвет контура
            "fill_color": self.fill_color,  # цвет заливки
            "flip_horizontal": getattr(self, 'flip_horizontal', False),  # отражение по горизонтали
            "flip_vertical": getattr(self, 'flip_vertical', False)  # отражение по вертикали
        }
        
        return base_dict