import json
from tkinter import filedialog, messagebox, simpledialog

# Импорт глобальных переменных конфигурации
from config import elements, sections, next_arrow_pos, next_path_pos, next_signal_pos, next_station_pos, next_buffer_pos, next_text_pos, active_animations, root

# Импорт классов элементов схемы
from path import PathElement
from signals import SingleSignal, DoubleSignal, SingleSignalMirrored, DoubleSignalMirrored
from station_label import StationLabel
from buffer_stop import BufferStop, BufferStopMirrored
from text_label import TextLabel
from clock_widget import ClockWidget
from draggable import DraggableMixin

# Импорт классов стрелок (обновленные названия)
from arrows_plus import *
from arrows_minus import *

# Импорт функции сохранения пути
from auto_load import save_last_schema_path


def load_schema(canvas, filename=None, auto_load=False, ui_manager=None):
    # Загрузка схемы из JSON-файла
    
    if filename is None:
        filename = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not filename:
            return False

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            schema_data = json.load(f)

        if not auto_load:
            if not messagebox.askyesno("Подтверждение", "Загрузка новой схемы удалит текущую. Продолжить?"):
                return False

        # Очистка текущей схемы
        clear_schema(canvas, auto_load=auto_load)

        # Обновленный словарь классов с новыми названиями
        class_dict = {
            # Минусовые стрелки
            "ARMLineDownRight": ARMLineDownRight,
            "ARMLineDownLeft": ARMLineDownLeft,
            "ARMLineUpRight": ARMLineUpRight,
            "ARMLineUpLeft": ARMLineUpLeft,
            # Минусовые стрелки без линии
            "ARMLineDownRightNoLine": ARMLineDownRightNoLine,
            "ARMLineDownLeftNoLine": ARMLineDownLeftNoLine,
            "ARMLineUpRightNoLine": ARMLineUpRightNoLine,
            "ARMLineUpLeftNoLine": ARMLineUpLeftNoLine,
            # Плюсовые стрелки
            "ARMUpLineUpLeft": ARMUpLineUpLeft,
            "ARMUpLineUpRight": ARMUpLineUpRight,
            "ARMUpLineDownLeft": ARMUpLineDownLeft,
            "ARMUpLineDownRight": ARMUpLineDownRight,
            # Плюсовые стрелки Short
            "ARMUpLineUpLeftShort": ARMUpLineUpLeftShort,
            "ARMUpLineUpRightShort": ARMUpLineUpRightShort,
            "ARMUpLineDownLeftShort": ARMUpLineDownLeftShort,
            "ARMUpLineDownRightShort": ARMUpLineDownRightShort,
            # Копии плюсовых стрелок
            "ARMUpLineUpLeftCopy": ARMUpLineUpLeftCopy,
            "ARMUpLineUpRightCopy": ARMUpLineUpRightCopy,
            "ARMUpLineDownLeftCopy": ARMUpLineDownLeftCopy,
            "ARMUpLineDownRightCopy": ARMUpLineDownRightCopy,
            # Другие элементы
            "PathElement": PathElement,
            "SingleSignal": SingleSignal,
            "DoubleSignal": DoubleSignal,
            "SingleSignalMirrored": SingleSignalMirrored,
            "DoubleSignalMirrored": DoubleSignalMirrored,
            "StationLabel": StationLabel,
            "BufferStop": BufferStop,
            "BufferStopMirrored": BufferStopMirrored,
            "TextLabel": TextLabel,
            "ClockWidget": ClockWidget
        }

        # Для обратной совместимости со старыми файлами
        legacy_class_dict = {
            "ARMLinePlus": ARMLineDownRight,
            "ARMLineMinus": ARMLineDownLeft,
            "ARMLinePlusInverted": ARMLineUpRight,
            "ARMLineMinusInverted": ARMLineUpLeft,
            "ARMUpLinePlus": ARMUpLineUpLeft,
            "ARMUpLineMinus": ARMUpLineUpRight,
            "ARMUpLinePlusInverted": ARMUpLineDownLeft,
            "ARMUpLineMinusInverted": ARMUpLineDownRight,
            "ARMUpLinePlusShortLeft": ARMUpLineUpLeftShort,
            "ARMUpLineMinusShortLeft": ARMUpLineUpRightShort,
            "ARMUpLinePlusInvertedShortLeft": ARMUpLineDownLeftShort,
            "ARMUpLineMinusInvertedShortLeft": ARMUpLineDownRightShort,
            "ARMUpLinePlusShortLeftCopy": ARMUpLineUpLeftCopy,
            "ARMUpLinePlusShortRightCopy": ARMUpLineUpRightCopy,
            "ARMUpLinePlusInvertedShortLeftCopy": ARMUpLineDownLeftCopy,
            "ARMUpLinePlusInvertedShortRightCopy": ARMUpLineDownRightCopy,
            "ARMLinePlusNoLine": ARMLineDownRightNoLine,
            "ARMLineMinusNoLine": ARMLineDownLeftNoLine,
            "ARMLinePlusInvertedNoLine": ARMLineUpRightNoLine,
            "ARMLineMinusInvertedNoLine": ARMLineUpLeftNoLine,
        }

        loaded_elements = []

        for elem_data in schema_data["elements"]:
            class_name = elem_data["class_name"]

            # Проверяем сначала новые имена, потом старые для совместимости
            cls = None
            if class_name in class_dict:
                cls = class_dict[class_name]
            elif class_name in legacy_class_dict:
                cls = legacy_class_dict[class_name]
                print(f"[LOAD] Конвертация старого класса {class_name} -> {cls.__name__}")

            if cls:
                elem_data_copy = elem_data.copy()
                del elem_data_copy["class_name"]

                # Для сигналов
                if class_name in ["SingleSignal", "DoubleSignal", "SingleSignalMirrored", "DoubleSignalMirrored"]:
                    elem_data_copy.pop("length", None)
                    elem_data_copy.pop("width", None)
                    elem_data_copy.pop("outline_color", None)
                    elem_data_copy.pop("fill_color", None)
                    elem_data_copy.pop("flip_horizontal", None)
                    elem_data_copy.pop("flip_vertical", None)
                    elem_data_copy.pop("hide_line", None)
                    
                    # Для маневровых сигналов (SingleSignal) по умолчанию black
                    if class_name in ["SingleSignal", "SingleSignalMirrored"]:
                        if "color" not in elem_data_copy or elem_data_copy.get("color") == "blue":
                            elem_data_copy["color"] = "black"
                    else:
                        if "color" not in elem_data_copy:
                            elem_data_copy["color"] = "red"
                    
                    if "name" not in elem_data_copy:
                        elem_data_copy["name"] = ""
                    if "show_name" not in elem_data_copy:
                        elem_data_copy["show_name"] = False
                    if "mirrored" not in elem_data_copy:
                        elem_data_copy["mirrored"] = False
                    if "text_x" not in elem_data_copy:
                        elem_data_copy["text_x"] = None
                    if "text_y" not in elem_data_copy:
                        elem_data_copy["text_y"] = None
                
                # Для PathElement
                elif class_name == "PathElement":
                    if "name" not in elem_data_copy:
                        elem_data_copy["name"] = f"Путь {len(loaded_elements) + 1}"
                    if "show_name" not in elem_data_copy:
                        elem_data_copy["show_name"] = True
                    if "length" not in elem_data_copy:
                        elem_data_copy["length"] = 150
                    if "width" not in elem_data_copy:
                        elem_data_copy["width"] = 8
                    if "outline_color" not in elem_data_copy:
                        elem_data_copy["outline_color"] = "white"
                    if "fill_color" not in elem_data_copy:
                        elem_data_copy["fill_color"] = "black"
                    elem_data_copy.pop("hide_line", None)
                    elem_data_copy.pop("mirrored", None)
                
                # Для StationLabel
                elif class_name == "StationLabel":
                    if "text" not in elem_data_copy:
                        elem_data_copy["text"] = "СТАНЦИЯ"
                    if "font_size" not in elem_data_copy:
                        elem_data_copy["font_size"] = 16
                    if "padding_x" not in elem_data_copy:
                        elem_data_copy["padding_x"] = 20
                    if "padding_y" not in elem_data_copy:
                        elem_data_copy["padding_y"] = 10
                    elem_data_copy.pop("hide_line", None)
                    elem_data_copy.pop("mirrored", None)
                
                # Для BufferStop
                elif class_name == "BufferStop":
                    if "name" not in elem_data_copy:
                        elem_data_copy["name"] = f"Тупик {len(loaded_elements) + 1}"
                    if "show_name" not in elem_data_copy:
                        elem_data_copy["show_name"] = True
                    if "length" not in elem_data_copy:
                        elem_data_copy["length"] = 150
                    if "direction" not in elem_data_copy:
                        elem_data_copy["direction"] = "left"
                    if "line_width" not in elem_data_copy:
                        elem_data_copy["line_width"] = 8
                    elem_data_copy.pop("width", None)
                    elem_data_copy.pop("outline_color", None)
                    elem_data_copy.pop("fill_color", None)
                    elem_data_copy.pop("hide_line", None)
                    elem_data_copy.pop("mirrored", None)
                
                # Для BufferStopMirrored
                elif class_name == "BufferStopMirrored":
                    if "name" not in elem_data_copy:
                        elem_data_copy["name"] = f"Тупик {len(loaded_elements) + 1}"
                    if "show_name" not in elem_data_copy:
                        elem_data_copy["show_name"] = True
                    if "length" not in elem_data_copy:
                        elem_data_copy["length"] = 150
                    if "line_width" not in elem_data_copy:
                        elem_data_copy["line_width"] = 8
                    elem_data_copy.pop("direction", None)
                    elem_data_copy.pop("width", None)
                    elem_data_copy.pop("outline_color", None)
                    elem_data_copy.pop("fill_color", None)
                    elem_data_copy.pop("hide_line", None)
                    elem_data_copy.pop("mirrored", None)
                
                # Для TextLabel
                elif class_name == "TextLabel":
                    if "text" not in elem_data_copy:
                        elem_data_copy["text"] = "Текст"
                    if "font_size" not in elem_data_copy:
                        elem_data_copy["font_size"] = 20
                    if "text_color" not in elem_data_copy:
                        elem_data_copy["text_color"] = "white"
                    elem_data_copy.pop("hide_line", None)
                    elem_data_copy.pop("mirrored", None)
                    elem_data_copy.pop("length", None)
                    elem_data_copy.pop("width", None)
                    elem_data_copy.pop("outline_color", None)
                    elem_data_copy.pop("fill_color", None)
                    elem_data_copy.pop("direction", None)
                    elem_data_copy.pop("line_width", None)
                
                # Для ClockWidget
                elif class_name == "ClockWidget":
                    if "font_size" not in elem_data_copy:
                        elem_data_copy["font_size"] = 16
                    if "show_seconds" not in elem_data_copy:
                        elem_data_copy["show_seconds"] = True
                    if "show_date" not in elem_data_copy:
                        elem_data_copy["show_date"] = True
                    if "text_color" not in elem_data_copy:
                        elem_data_copy["text_color"] = "white"
                    elem_data_copy.pop("hide_line", None)
                    elem_data_copy.pop("mirrored", None)
                    elem_data_copy.pop("length", None)
                    elem_data_copy.pop("width", None)
                    elem_data_copy.pop("outline_color", None)
                    elem_data_copy.pop("fill_color", None)
                    elem_data_copy.pop("direction", None)
                    elem_data_copy.pop("line_width", None)
                
                # Для стрелок
                else:
                    elem_data_copy.pop("color", None)
                    elem_data_copy.pop("mirrored", None)
                    
                    if "length" not in elem_data_copy:
                        elem_data_copy["length"] = 50
                    if "width" not in elem_data_copy:
                        elem_data_copy["width"] = 8
                    if "outline_color" not in elem_data_copy:
                        elem_data_copy["outline_color"] = "white"
                    if "fill_color" not in elem_data_copy:
                        elem_data_copy["fill_color"] = "black"
                    if "flip_horizontal" not in elem_data_copy:
                        elem_data_copy["flip_horizontal"] = False
                    if "flip_vertical" not in elem_data_copy:
                        elem_data_copy["flip_vertical"] = False
                    if "hide_line" not in elem_data_copy:
                        elem_data_copy["hide_line"] = False
                    if "name" not in elem_data_copy:
                        elem_data_copy["name"] = ""
                    if "show_name" not in elem_data_copy:
                        elem_data_copy["show_name"] = False
                    if "text_x" not in elem_data_copy:
                        elem_data_copy["text_x"] = None
                    if "text_y" not in elem_data_copy:
                        elem_data_copy["text_y"] = None

                try:
                    elem = cls(canvas, **elem_data_copy)
                    loaded_elements.append(elem)
                    print(f"Загружен элемент: {cls.__name__}")

                except Exception as e:
                    print(f"Ошибка при создании элемента {class_name}: {e}")
                    
                    try:
                        if class_name == "PathElement":
                            elem = PathElement(canvas, elem_data.get("x", 800), elem_data.get("y", 500))
                        elif class_name == "StationLabel":
                            elem = StationLabel(canvas, elem_data.get("x", 500), elem_data.get("y", 300), 
                                              text=elem_data.get("text", "СТАНЦИЯ"))
                        elif class_name == "BufferStop":
                            elem = BufferStop(canvas, elem_data.get("x", 700), elem_data.get("y", 400),
                                            direction=elem_data.get("direction", "left"),
                                            length=elem_data.get("length", 150),
                                            line_width=elem_data.get("line_width", 8),
                                            name=elem_data.get("name", "Тупик"),
                                            show_name=elem_data.get("show_name", True))
                        elif class_name == "BufferStopMirrored":
                            elem = BufferStopMirrored(canvas, elem_data.get("x", 700), elem_data.get("y", 400),
                                            length=elem_data.get("length", 150),
                                            line_width=elem_data.get("line_width", 8),
                                            name=elem_data.get("name", "Тупик зерк"),
                                            show_name=elem_data.get("show_name", True))
                        elif class_name == "TextLabel":
                            elem = TextLabel(canvas, elem_data.get("x", 600), elem_data.get("y", 200),
                                            text=elem_data.get("text", "Текст"),
                                            font_size=elem_data.get("font_size", 20),
                                            text_color=elem_data.get("text_color", "white"))
                        elif class_name == "ClockWidget":
                            elem = ClockWidget(canvas, elem_data.get("x", 100), elem_data.get("y", 100))
                        else:
                            # Для стрелок используем значение по умолчанию
                            if "DownRight" in class_name or "Plus" in class_name:
                                elem = ARMLineDownRight(canvas, elem_data.get("x", 200), elem_data.get("y", 200))
                            else:
                                elem = ARMUpLineUpLeft(canvas, elem_data.get("x", 200), elem_data.get("y", 200))
                        loaded_elements.append(elem)
                    except:
                        pass

        # Очищаем и заполняем elements
        elements.clear()
        elements.extend(loaded_elements)

        # Загрузка секций
        from section import Section

        sections.clear()

        for section_data in schema_data.get("sections", []):
            section_elements = []
            for elem_idx in section_data["elements"]:
                if 0 <= elem_idx < len(loaded_elements):
                    section_elements.append(loaded_elements[elem_idx])
            if section_elements:
                section = Section(canvas, section_data["name"], section_elements)
                section.color_state = section_data.get("color_state", 0)
                section.fill_color = section_data.get("fill_color", "black")
                section.visible = section_data.get("visible", True)
                section.text_x = section_data.get("text_x", None)
                section.text_y = section_data.get("text_y", None)
                sections.append(section)
                for element in section_elements:
                    element.section = section
                section.draw_section_name()

        # Восстановление привязок и цветов
        if ui_manager:
            print("[LOAD] Восстановление привязок и цветов...")

            # 1. Загружаем цвета поездных сигналов - ВСЕГДА КРАСНЫЕ
            train_colors = schema_data.get("train_signal_colors", {})
            for button_name, color in train_colors.items():
                if button_name in ui_manager.train_signal_colors:
                    # Игнорируем цвет из файла, всегда ставим КРАСНЫЙ
                    ui_manager.train_signal_colors[button_name] = "red"
                    print(f"  Поездной сигнал {button_name}: принудительно КРАСНЫЙ")
                    
                    # Применяем красный цвет к сигналу
                    signal = ui_manager.train_signal_bindings.get(button_name)
                    if signal:
                        ui_manager.set_signal_color(signal, "red")
                        print(f"  Применён КРАСНЫЙ цвет к поездному сигналу {button_name}")

            # 2. Загружаем цвета маневровых сигналов (ТОЛЬКО ДЛЯ SingleSignal)
            shunting_colors = schema_data.get("shunting_signal_colors", {})
            for button_name, color in shunting_colors.items():
                # Проверяем, что это маневровый сигнал (SingleSignal), а не поездной (DoubleSignal)
                signal = ui_manager.shunting_signal_bindings.get(button_name)
                if signal and isinstance(signal, (SingleSignal, SingleSignalMirrored)):
                    if button_name in ui_manager.shunting_signal_colors:
                        if color == "blue" or color is None:
                            ui_manager.shunting_signal_colors[button_name] = "black"
                        else:
                            ui_manager.shunting_signal_colors[button_name] = color
                        print(f"  Загружен цвет маневрового сигнала {button_name}: {ui_manager.shunting_signal_colors[button_name]}")
                        
                        # Применяем цвет ТОЛЬКО для маневровых сигналов (SingleSignal)
                        if signal and isinstance(signal, (SingleSignal, SingleSignalMirrored)):
                            ui_manager.set_signal_color(signal, ui_manager.shunting_signal_colors[button_name])
                            print(f"  Применён цвет к маневровому сигналу {button_name}: {ui_manager.shunting_signal_colors[button_name]}")
                else:
                    # Это поездной сигнал - игнорируем, оставляем красный
                    print(f"  Игнорируем цвет для поездного сигнала {button_name} (оставляем КРАСНЫЙ)")

            # 3. Восстанавливаем бинды поездных
            train_bindings = schema_data.get("train_signal_bindings", {})
            for button_name, signal_index in train_bindings.items():
                if isinstance(signal_index, int) and 0 <= signal_index < len(loaded_elements):
                    signal = loaded_elements[signal_index]
                    if isinstance(signal, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                        ui_manager.train_signal_bindings[button_name] = signal
                        print(f"  Бинд поездного: {button_name} -> {signal.name if signal.name else 'без имени'}")
                        
                        # После привязки применяем красный цвет
                        ui_manager.set_signal_color(signal, "red")
                        ui_manager.train_signal_colors[button_name] = "red"
                        print(f"  Применён КРАСНЫЙ цвет к привязанному поездному {button_name}")

            # 4. Восстанавливаем бинды пригласительных
            invite_bindings = schema_data.get("invite_signal_bindings", {})
            for button_name, signal_index in invite_bindings.items():
                if isinstance(signal_index, int) and 0 <= signal_index < len(loaded_elements):
                    signal = loaded_elements[signal_index]
                    if isinstance(signal, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                        ui_manager.invite_signal_bindings[button_name] = signal
                        print(f"  Бинд пригласительного: {button_name} -> {signal.name if signal.name else 'без имени'}")

            # 5. Восстанавливаем бинды маневровых
            shunting_bindings = schema_data.get("shunting_signal_bindings", {})
            for button_name, signal_index in shunting_bindings.items():
                if isinstance(signal_index, int) and 0 <= signal_index < len(loaded_elements):
                    signal = loaded_elements[signal_index]
                    if isinstance(signal, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                        ui_manager.shunting_signal_bindings[button_name] = signal
                        print(f"  Бинд маневрового: {button_name} -> {signal.name if signal.name else 'без имени'}")
                        
                        # После привязки применяем цвет ТОЛЬКО для SingleSignal
                        if isinstance(signal, (SingleSignal, SingleSignalMirrored)):
                            color = ui_manager.shunting_signal_colors.get(button_name, "black")
                            ui_manager.set_signal_color(signal, color)
                            print(f"  Применён цвет к привязанному маневровому {button_name}: {color}")

            # 6. Восстанавливаем привязки стрелок
            arrow_bindings_data = schema_data.get("arrow_bindings", {})
            for button_num, arrow_index in arrow_bindings_data.items():
                if isinstance(arrow_index, int) and 0 <= arrow_index < len(loaded_elements):
                    arrow = loaded_elements[arrow_index]
                    ui_manager.arrow_bindings[button_num] = arrow
                    print(f"  Восстановлена привязка стрелки: кнопка {button_num} -> индекс {arrow_index}")
                    
                    if ui_manager and hasattr(ui_manager, 'sync_arrow_state_from_element'):
                        ui_manager.sync_arrow_state_from_element(button_num, arrow)
                    
                    # Обновляем цвет таблетки в зависимости от режима
                    if button_num in ui_manager.arrow_states:
                        ui_manager.update_rect_indicator_color(button_num)

            # 7. Восстанавливаем состояния стрелок
            arrow_states_data = schema_data.get("arrow_states", {})
            for button_num, state_data in arrow_states_data.items():
                if button_num in ui_manager.arrow_states:
                    ui_manager.arrow_states[button_num]["state"] = state_data.get("state")
                    if state_data.get("state"):
                        ui_manager.set_indicator_state(button_num, state_data["state"])
                    # Обновляем цвет таблетки для состояния "no_control"
                    if state_data.get("state") == "no_control":
                        ui_manager.update_rect_indicator_color(button_num)

            # 8. Восстанавливаем названия
            print("[LOAD] Восстановление названий светофоров...")

            for button_name, signal in ui_manager.train_signal_bindings.items():
                if signal and signal in loaded_elements and (not signal.name or signal.name == ""):
                    signal.name = button_name
                    signal.show_name = True
                    signal.redraw()

            for button_name, signal in ui_manager.invite_signal_bindings.items():
                if signal and signal in loaded_elements and (not signal.name or signal.name == ""):
                    signal.name = button_name
                    signal.show_name = True
                    signal.redraw()

            for button_name, signal in ui_manager.shunting_signal_bindings.items():
                if signal and signal in loaded_elements and (not signal.name or signal.name == ""):
                    signal.name = button_name
                    signal.show_name = True
                    signal.redraw()

            # 9. Восстанавливаем цвета для непривязанных сигналов
            print("[LOAD] Восстановление цветов для непривязанных сигналов...")
            # !!! ВАЖНО: для поездных сигналов (DoubleSignal) всегда красный !!!
            
            all_signal_colors = schema_data.get("all_signal_colors", {})
            for key, color in all_signal_colors.items():
                parts = key.split("_")
                if len(parts) == 2 and parts[0] == "signal":
                    try:
                        idx = int(parts[1])
                        if 0 <= idx < len(loaded_elements):
                            signal = loaded_elements[idx]
                            if isinstance(signal, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                                # Проверяем, привязан ли сигнал
                                is_bound = (signal in ui_manager.train_signal_bindings.values() or 
                                           signal in ui_manager.shunting_signal_bindings.values() or
                                           signal in ui_manager.invite_signal_bindings.values())
                                if not is_bound:
                                    # Определяем тип сигнала по классу
                                    if isinstance(signal, (DoubleSignal, DoubleSignalMirrored)):
                                        # Поездные сигналы - ВСЕГДА КРАСНЫЕ
                                        final_color = "red"
                                        print(f"  Поездной сигнал {signal.name if signal.name else 'без имени'} -> КРАСНЫЙ (принудительно)")
                                    elif isinstance(signal, (SingleSignal, SingleSignalMirrored)):
                                        # Маневровые сигналы - чёрные
                                        final_color = "black"
                                        print(f"  Маневровый сигнал {signal.name if signal.name else 'без имени'} -> ЧЁРНЫЙ")
                                    else:
                                        final_color = color if color != "blue" else "red"
                                    
                                    ui_manager.set_signal_color(signal, final_color)
                                    print(f"  Восстановлен цвет непривязанного сигнала: {signal.name if signal.name else 'без имени'} -> {final_color}")
                    except:
                        pass

            # 10. Обновляем UI кнопки
            ui_manager.update_train_buttons_colors()
            ui_manager.update_invite_buttons_colors()
            ui_manager.update_shunting_buttons_colors()
            
            # 11. Восстановление маршрутов (БЕЗ активации подсветки)
            routes_data = schema_data.get("routes", [])
            if routes_data:
                ui_manager.route_system.from_dict(routes_data, loaded_elements, sections)
                print(f"[LOAD] Восстановлено {len(routes_data)} маршрутов (подсветка не активирована)")

            # 12. Восстановление полных маршрутов (только данные, без подсветки)
            full_routes_data = schema_data.get("full_routes", [])
            if full_routes_data and hasattr(ui_manager, 'full_route_system'):
                ui_manager.full_route_system.from_dict(full_routes_data, loaded_elements, sections)
                print(f"[LOAD] Восстановлено {len(full_routes_data)} полных маршрутов")
            
            # 13. Гарантируем что никакие маршруты не подсвечены после загрузки
            if hasattr(ui_manager, 'full_route_system'):
                # Сбрасываем active_routes, при загрузке маршруты неактивны
                ui_manager.full_route_system.active_routes.clear()
            if hasattr(ui_manager, 'route_system'):
                ui_manager.route_system._current_active_routes.clear()
                ui_manager.route_system.active_route = None

        # Восстанавливаем позиции (только при ручной загрузке)
        if not auto_load:
            if "next_arrow_pos" in schema_data:
                next_arrow_pos.update(schema_data["next_arrow_pos"])
            if "next_path_pos" in schema_data:
                next_path_pos.update(schema_data["next_path_pos"])
            if "next_signal_pos" in schema_data:
                next_signal_pos.update(schema_data["next_signal_pos"])
            if "next_station_pos" in schema_data:
                next_station_pos.update(schema_data["next_station_pos"])
            if "next_buffer_pos" in schema_data:
                next_buffer_pos.update(schema_data["next_buffer_pos"])
            if "next_text_pos" in schema_data:
                next_text_pos.update(schema_data["next_text_pos"])

        # Сохраняем путь только при ручной загрузке
        if not auto_load:
            save_last_schema_path(filename)
            messagebox.showinfo("Успех", f"Схема успешно загружена из файла:\n{filename}\nЗагружено элементов: {len(loaded_elements)}")
        else:
            print(f"Автоматически загружена схема: {filename}")
        
        return True

    except Exception as e:
        if not auto_load:
            messagebox.showerror("Ошибка", f"Не удалось загрузить схему:\n{str(e)}")
        else:
            print(f"Не удалось загрузить схему: {e}")
        return False


def save_schema(canvas, ui_manager=None):
    # Сохранение схемы в JSON-файл

    if not elements and not sections:
        messagebox.showwarning("Предупреждение", "Нет элементов для сохранения!")
        return

    filename = filedialog.asksaveasfilename(
        defaultextension=".json",
        filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
    )

    if not filename:
        return

    try:
        elements_data = []

        # Сохраняем цвета поездных светофоров
        train_colors = {}
        if ui_manager and hasattr(ui_manager, 'train_signal_bindings'):
            for button_name, signal in ui_manager.train_signal_bindings.items():
                if signal:
                    train_colors[button_name] = signal.current_color if hasattr(signal, 'current_color') else "red"

        # Сохраняем привязки поездных светофоров
        train_bindings = {}
        if ui_manager and hasattr(ui_manager, 'train_signal_bindings'):
            for button_name, signal in ui_manager.train_signal_bindings.items():
                if signal and signal in elements:
                    signal_index = elements.index(signal)
                    train_bindings[button_name] = signal_index

        # Сохраняем привязки пригласительных сигналов
        invite_bindings = {}
        if ui_manager and hasattr(ui_manager, 'invite_signal_bindings'):
            for button_name, signal in ui_manager.invite_signal_bindings.items():
                if signal and signal in elements:
                    signal_index = elements.index(signal)
                    invite_bindings[button_name] = signal_index

        # Сохраняем цвета маневровых светофоров
        shunting_colors = {}
        if ui_manager and hasattr(ui_manager, 'shunting_signal_bindings'):
            for button_name, signal in ui_manager.shunting_signal_bindings.items():
                if signal:
                    shunting_colors[button_name] = signal.current_color if hasattr(signal, 'current_color') else "black"

        # Сохраняем привязки маневровых сигналов
        shunting_bindings = {}
        if ui_manager and hasattr(ui_manager, 'shunting_signal_bindings'):
            for button_name, signal in ui_manager.shunting_signal_bindings.items():
                if signal and signal in elements:
                    signal_index = elements.index(signal)
                    shunting_bindings[button_name] = signal_index

        # Сохраняем цвета для всех сигналов
        all_signal_colors = {}
        for idx, elem in enumerate(elements):
            if isinstance(elem, (SingleSignal, SingleSignalMirrored, DoubleSignal, DoubleSignalMirrored)):
                all_signal_colors[f"signal_{idx}"] = elem.current_color if hasattr(elem, 'current_color') else "red"

        # Сохраняем привязки стрелок
        arrow_bindings_data = {}
        if ui_manager and hasattr(ui_manager, 'arrow_bindings'):
            for button_num, arrow in ui_manager.arrow_bindings.items():
                if arrow and arrow in elements:
                    arrow_index = elements.index(arrow)
                    arrow_bindings_data[button_num] = arrow_index
        
        # Сохраняем состояния стрелок
        arrow_states_data = {}
        if ui_manager and hasattr(ui_manager, 'arrow_states'):
            for button_num, state_data in ui_manager.arrow_states.items():
                arrow_states_data[button_num] = {
                    "state": state_data.get("state")
                }
        
        # Сохраняем маршруты
        routes_data = []
        if ui_manager and hasattr(ui_manager, 'route_system'):
            routes_data = ui_manager.route_system.to_dict()
            print(f"[SAVE] Сохраняется {len(routes_data)} маршрутов")

        # Сохраняем полные маршруты
        full_routes_data = []
        if ui_manager and hasattr(ui_manager, 'full_route_system'):
            full_routes_data = ui_manager.full_route_system.to_dict()
            print(f"[SAVE] Сохраняется {len(full_routes_data)} полных маршрутов")

        for elem in elements:
            # Принудительно обновляем координаты текста перед сохранением
            if hasattr(elem, 'text_id') and elem.text_id and hasattr(elem, 'show_name') and elem.show_name:
                try:
                    coords = canvas.coords(elem.text_id)
                    if coords and len(coords) >= 2:
                        elem.text_x = coords[0]
                        elem.text_y = coords[1]
                except:
                    pass
            
            elem_dict = elem.to_dict()
            
            if isinstance(elem, (PathElement, StationLabel, BufferStop, BufferStopMirrored, TextLabel, ClockWidget)):
                elements_data.append(elem_dict)
            else:
                basic_dict = {
                    "class_name": elem_dict["class_name"],
                    "x": elem_dict["x"],
                    "y": elem_dict["y"],
                    "length": elem_dict.get("length", 50),
                    "width": elem_dict.get("width", 8),
                    "outline_color": elem_dict.get("outline_color", "white"),
                    "fill_color": elem_dict.get("fill_color", "black"),
                    "flip_horizontal": elem_dict.get("flip_horizontal", False),
                    "flip_vertical": elem_dict.get("flip_vertical", False),
                    "mirrored": elem_dict.get("mirrored", False),
                    "color": elem_dict.get("color", "black"),
                    "name": elem_dict.get("name", ""),
                    "show_name": elem_dict.get("show_name", False),
                    "hide_line": elem_dict.get("hide_line", False),
                    "text_x": elem_dict.get("text_x"),
                    "text_y": elem_dict.get("text_y")
                }
                elements_data.append(basic_dict)

        schema_data = {
            "elements": elements_data,
            "sections": [section.to_dict() for section in sections],
            "train_signal_colors": train_colors,
            "train_signal_bindings": train_bindings,
            "invite_signal_bindings": invite_bindings,
            "shunting_signal_colors": shunting_colors,
            "shunting_signal_bindings": shunting_bindings,
            "all_signal_colors": all_signal_colors,
            "arrow_bindings": arrow_bindings_data,
            "arrow_states": arrow_states_data,
            "routes": routes_data,
            "full_routes": full_routes_data,
            "next_arrow_pos": next_arrow_pos,
            "next_path_pos": next_path_pos,
            "next_signal_pos": next_signal_pos,
            "next_station_pos": next_station_pos,
            "next_buffer_pos": next_buffer_pos,
            "next_text_pos": next_text_pos,
            "version": "2.0"
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(schema_data, f, ensure_ascii=False, indent=2)

        # Сохраняем путь к последней схеме
        save_last_schema_path(filename)
        
        messagebox.showinfo("Успех", f"Схема успешно сохранена в файл:\n{filename}")

    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось сохранить схему:\n{str(e)}")


def clear_schema(canvas, auto_load=False):
    # Очистка текущей схемы

    from animation import stop_animation_for_arrow

    if not auto_load:
        if not messagebox.askyesno("Подтверждение", "Вы точно хотите очистить схему?"):
            return

        password = simpledialog.askstring("Пароль", "Введите пароль для очистки схемы:", show='*')
        if password != "0000":
            messagebox.showerror("Ошибка", "Неверный пароль! Очистка отменена.")
            return

    for arrow, animation_id in list(active_animations.items()):
        if root:
            try:
                root.after_cancel(animation_id)
            except:
                pass
        if arrow in elements:
            arrow.minus_animation_active = False
            arrow.plus_animation_active = False
            arrow.minus_animation_id = None
            arrow.plus_animation_id = None

    active_animations.clear()

    for element in elements:
        if hasattr(element, 'stop_blinking'):
            element.stop_blinking()
        if hasattr(element, 'stop_updating'):
            element.stop_updating()

    for section in sections:
        section.stop_animation_for_section()

    for elem in elements:
        elem.delete()

    for section in sections:
        section.delete()

    elements.clear()
    sections.clear()

    # Сбрасываем позиции только при ручной очистке
    if not auto_load:
        next_arrow_pos.update({"x": 200, "y": 200})
        next_path_pos.update({"x": 800, "y": 500})
        next_signal_pos.update({"x": 1000, "y": 200})
        next_station_pos.update({"x": 500, "y": 300})
        next_buffer_pos.update({"x": 700, "y": 400})
        next_text_pos.update({"x": 600, "y": 200})

        messagebox.showinfo("Схема успешно очищена")