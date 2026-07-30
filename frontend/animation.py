import math
from config import elements as global_elements, active_animations, VISUAL_OFFSETS, root, _ui_manager_ref
from arrows_plus import *
from arrows_minus import *


PLUS_ANIMATION_SEQUENCES = {
    # Плюсовые стрелки -> соответствующие минусовые (такого же направления)
    "ARMUpLineUpLeft": [
        ARMUpLineUpLeft, ARMUpLineUpLeftShort, ARMLineUpLeft,
        ARMUpLineUpLeftShort, ARMUpLineUpLeft
    ],
    "ARMUpLineUpRight": [
        ARMUpLineUpRight, ARMUpLineUpRightShort, ARMLineUpRight,
        ARMUpLineUpRightShort, ARMUpLineUpRight
    ],
    "ARMUpLineDownLeft": [
        ARMUpLineDownLeft, ARMUpLineDownLeftShort, ARMLineDownLeft,
        ARMUpLineDownLeftShort, ARMUpLineDownLeft
    ],
    "ARMUpLineDownRight": [
        ARMUpLineDownRight, ARMUpLineDownRightShort, ARMLineDownRight,
        ARMUpLineDownRightShort, ARMUpLineDownRight
    ],
    
    # Short версии плюсовых
    "ARMUpLineUpLeftShort": [
        ARMUpLineUpLeftShort, ARMLineUpLeft, ARMUpLineUpLeftShort,
        ARMUpLineUpLeft, ARMUpLineUpLeftShort
    ],
    "ARMUpLineUpRightShort": [
        ARMUpLineUpRightShort, ARMLineUpRight, ARMUpLineUpRightShort,
        ARMUpLineUpRight, ARMUpLineUpRightShort
    ],
    "ARMUpLineDownLeftShort": [
        ARMUpLineDownLeftShort, ARMLineDownLeft, ARMUpLineDownLeftShort,
        ARMUpLineDownLeft, ARMUpLineDownLeftShort
    ],
    "ARMUpLineDownRightShort": [
        ARMUpLineDownRightShort, ARMLineDownRight, ARMUpLineDownRightShort,
        ARMUpLineDownRight, ARMUpLineDownRightShort
    ],
    
    # Copy версии
    "ARMUpLineUpLeftCopy": [
        ARMUpLineUpLeftCopy, ARMUpLineUpLeftCopy, ARMUpLineUpLeftCopy,
        ARMLineUpLeftNoLine, ARMUpLineUpLeftCopy
    ],
    "ARMUpLineUpRightCopy": [
        ARMUpLineUpRightCopy, ARMUpLineUpRightCopy, ARMUpLineUpRightCopy,
        ARMLineUpRightNoLine, ARMUpLineUpRightCopy
    ],
    "ARMUpLineDownLeftCopy": [
        ARMUpLineDownLeftCopy, ARMUpLineDownLeftCopy, ARMUpLineDownLeftCopy,
        ARMLineDownLeftNoLine, ARMUpLineDownLeftCopy
    ],
    "ARMUpLineDownRightCopy": [
        ARMUpLineDownRightCopy, ARMUpLineDownRightCopy, ARMUpLineDownRightCopy,
        ARMLineDownRightNoLine, ARMUpLineDownRightCopy
    ],
    
    # Минусовые стрелки (для анимации в плюс)
    "ARMLineUpLeft": [
        ARMLineUpLeft, ARMUpLineUpLeftShort, ARMUpLineUpLeft,
        ARMUpLineUpLeftShort, ARMLineUpLeft
    ],
    "ARMLineUpRight": [
        ARMLineUpRight, ARMUpLineUpRightShort, ARMUpLineUpRight,
        ARMUpLineUpRightShort, ARMLineUpRight
    ],
    "ARMLineDownLeft": [
        ARMLineDownLeft, ARMUpLineDownLeftShort, ARMUpLineDownLeft,
        ARMUpLineDownLeftShort, ARMLineDownLeft
    ],
    "ARMLineDownRight": [
        ARMLineDownRight, ARMUpLineDownRightShort, ARMUpLineDownRight,
        ARMUpLineDownRightShort, ARMLineDownRight
    ],
    
    # Минусовые без линии
    "ARMLineUpLeftNoLine": [
        ARMLineUpLeftNoLine, ARMUpLineUpLeftCopy, ARMUpLineUpLeftCopy,
        ARMUpLineUpLeftCopy, ARMLineUpLeftNoLine
    ],
    "ARMLineUpRightNoLine": [
        ARMLineUpRightNoLine, ARMUpLineUpRightCopy, ARMUpLineUpRightCopy,
        ARMUpLineUpRightCopy, ARMLineUpRightNoLine
    ],
    "ARMLineDownLeftNoLine": [
        ARMLineDownLeftNoLine, ARMUpLineDownLeftCopy, ARMUpLineDownLeftCopy,
        ARMUpLineDownLeftCopy, ARMLineDownLeftNoLine
    ],
    "ARMLineDownRightNoLine": [
        ARMLineDownRightNoLine, ARMUpLineDownRightCopy, ARMUpLineDownRightCopy,
        ARMUpLineDownRightCopy, ARMLineDownRightNoLine
    ],
}

MINUS_ANIMATION_SEQUENCES = {
    # Минусовые стрелки -> соответствующие плюсовые (такого же направления)
    "ARMLineUpLeft": [
        ARMLineUpLeft, ARMUpLineUpLeftShort, ARMUpLineUpLeft,
        ARMUpLineUpLeftShort, ARMLineUpLeft
    ],
    "ARMLineUpRight": [
        ARMLineUpRight, ARMUpLineUpRightShort, ARMUpLineUpRight,
        ARMUpLineUpRightShort, ARMLineUpRight
    ],
    "ARMLineDownLeft": [
        ARMLineDownLeft, ARMUpLineDownLeftShort, ARMUpLineDownLeft,
        ARMUpLineDownLeftShort, ARMLineDownLeft
    ],
    "ARMLineDownRight": [
        ARMLineDownRight, ARMUpLineDownRightShort, ARMUpLineDownRight,
        ARMUpLineDownRightShort, ARMLineDownRight
    ],
    
    # Плюсовые стрелки
    "ARMUpLineUpLeft": [
        ARMUpLineUpLeft, ARMUpLineUpLeftShort, ARMLineUpLeft,
        ARMUpLineUpLeftShort, ARMUpLineUpLeft
    ],
    "ARMUpLineUpRight": [
        ARMUpLineUpRight, ARMUpLineUpRightShort, ARMLineUpRight,
        ARMUpLineUpRightShort, ARMUpLineUpRight
    ],
    "ARMUpLineDownLeft": [
        ARMUpLineDownLeft, ARMUpLineDownLeftShort, ARMLineDownLeft,
        ARMUpLineDownLeftShort, ARMUpLineDownLeft
    ],
    "ARMUpLineDownRight": [
        ARMUpLineDownRight, ARMUpLineDownRightShort, ARMLineDownRight,
        ARMUpLineDownRightShort, ARMUpLineDownRight
    ],
    
    # Short версии
    "ARMUpLineUpLeftShort": [
        ARMUpLineUpLeftShort, ARMLineUpLeft, ARMUpLineUpLeftShort,
        ARMUpLineUpLeft, ARMUpLineUpLeftShort
    ],
    "ARMUpLineUpRightShort": [
        ARMUpLineUpRightShort, ARMLineUpRight, ARMUpLineUpRightShort,
        ARMUpLineUpRight, ARMUpLineUpRightShort
    ],
    "ARMUpLineDownLeftShort": [
        ARMUpLineDownLeftShort, ARMLineDownLeft, ARMUpLineDownLeftShort,
        ARMUpLineDownLeft, ARMUpLineDownLeftShort
    ],
    "ARMUpLineDownRightShort": [
        ARMUpLineDownRightShort, ARMLineDownRight, ARMUpLineDownRightShort,
        ARMUpLineDownRight, ARMUpLineDownRightShort
    ],
    
    # Copy версии
    "ARMUpLineUpLeftCopy": [
        ARMUpLineUpLeftCopy, ARMUpLineUpLeftCopy, ARMUpLineUpLeftCopy,
        ARMLineUpLeftNoLine, ARMUpLineUpLeftCopy
    ],
    "ARMUpLineUpRightCopy": [
        ARMUpLineUpRightCopy, ARMUpLineUpRightCopy, ARMUpLineUpRightCopy,
        ARMLineUpRightNoLine, ARMUpLineUpRightCopy
    ],
    "ARMUpLineDownLeftCopy": [
        ARMUpLineDownLeftCopy, ARMUpLineDownLeftCopy, ARMUpLineDownLeftCopy,
        ARMLineDownLeftNoLine, ARMUpLineDownLeftCopy
    ],
    "ARMUpLineDownRightCopy": [
        ARMUpLineDownRightCopy, ARMUpLineDownRightCopy, ARMUpLineDownRightCopy,
        ARMLineDownRightNoLine, ARMUpLineDownRightCopy
    ],
    
    # Минусовые без линии
    "ARMLineUpLeftNoLine": [
        ARMLineUpLeftNoLine, ARMUpLineUpLeftCopy, ARMUpLineUpLeftCopy,
        ARMUpLineUpLeftCopy, ARMLineUpLeftNoLine
    ],
    "ARMLineUpRightNoLine": [
        ARMLineUpRightNoLine, ARMUpLineUpRightCopy, ARMUpLineUpRightCopy,
        ARMUpLineUpRightCopy, ARMLineUpRightNoLine
    ],
    "ARMLineDownLeftNoLine": [
        ARMLineDownLeftNoLine, ARMUpLineDownLeftCopy, ARMUpLineDownLeftCopy,
        ARMUpLineDownLeftCopy, ARMLineDownLeftNoLine
    ],
    "ARMLineDownRightNoLine": [
        ARMLineDownRightNoLine, ARMUpLineDownRightCopy, ARMUpLineDownRightCopy,
        ARMUpLineDownRightCopy, ARMLineDownRightNoLine
    ],
}


def clear_route_highlights_for_arrow(arrow_name):
    
    if not _ui_manager_ref or not arrow_name:
        return
    
    try:
        # Сбрасываем подсветку обычных маршрутов
        for btn_name, route in list(_ui_manager_ref.route_system._current_active_routes.items()):
            if route.arrow_number == arrow_name:
                route.reset_paths_highlight(_ui_manager_ref.canvas)
                if route.arrow_position == "minus":
                    route.reset_section_highlight(_ui_manager_ref.canvas)
                else:
                    route.reset_single_arrow_highlight(_ui_manager_ref.canvas)
                _ui_manager_ref.set_route_button_state(btn_name, False, None)
                del _ui_manager_ref.route_system._current_active_routes[btn_name]
                break
        
        # Сбрасываем подсветку полных маршрутов
        _ui_manager_ref.full_route_system.deactivate_for_arrow(arrow_name)
    except Exception as e:
        print(f"[clear_route_highlights] Ошибка: {e}")


def transform_arrow(old_arrow, new_class, animation_type):

    if old_arrow.__class__ == new_class:
        return old_arrow

    if old_arrow not in global_elements:
        return None

    cx, cy = old_arrow.get_visual_center()

    fill_color = old_arrow.fill_color
    section = old_arrow.section
    length = old_arrow.length
    width = old_arrow.width
    hide_line = getattr(old_arrow, 'hide_line', False)
    
    name = getattr(old_arrow, 'name', '')
    show_name = getattr(old_arrow, 'show_name', False)
    text_x = getattr(old_arrow, 'text_x', None)
    text_y = getattr(old_arrow, 'text_y', None)
    
    # Сохраняем arrow_type (логическое состояние)
    arrow_type = getattr(old_arrow, 'arrow_type', None)
    
    idx = global_elements.index(old_arrow)
    
    animation_active = (old_arrow.plus_animation_active if animation_type == "plus" 
                       else old_arrow.minus_animation_active)
    
    target_state = getattr(old_arrow, '_target_state', None)
    animation_callback = getattr(old_arrow, '_animation_callback', None)
    stop_requested = getattr(old_arrow, '_stop_requested', False)
    stop_on_short = getattr(old_arrow, '_stop_on_short', False)
    original_state_for_no_control = getattr(old_arrow, '_original_state_for_no_control', None)
    no_control_active = getattr(old_arrow, '_no_control_active', False)
    
    old_arrow.delete()

    new_offset = VISUAL_OFFSETS.get(new_class, 0)

    new_arrow = new_class(
        old_arrow.canvas,
        cx - new_offset,
        cy,
        length=length,
        width=width,
        hide_line=hide_line,
        name=name,
        show_name=show_name,
        text_x=text_x,
        text_y=text_y
    )

    new_arrow.fill_color = fill_color
    
    # Восстанавливаем arrow_type (логическое состояние)
    if arrow_type is not None:
        new_arrow.arrow_type = arrow_type
    
    # Восстанавливаем флаг "Нет контроля"
    if no_control_active:
        new_arrow._no_control_active = True
    
    if new_arrow.arrow_type == "minus":
        if hasattr(new_arrow, 'diagonal_fill_ids'):
            for fill_id in new_arrow.diagonal_fill_ids:
                old_arrow.canvas.itemconfig(fill_id, fill=fill_color)
    else:
        if hasattr(new_arrow, 'horizontal_fill_ids'):
            for fill_id in new_arrow.horizontal_fill_ids:
                old_arrow.canvas.itemconfig(fill_id, fill=fill_color)
    
    new_arrow.section = section

    if animation_type == "plus":
        new_arrow.plus_animation_active = animation_active
    else:
        new_arrow.minus_animation_active = animation_active
    
    if target_state is not None:
        new_arrow._target_state = target_state
    if animation_callback is not None:
        new_arrow._animation_callback = animation_callback
    if stop_requested:
        new_arrow._stop_requested = stop_requested
    if stop_on_short:
        new_arrow._stop_on_short = stop_on_short
    if original_state_for_no_control is not None:
        new_arrow._original_state_for_no_control = original_state_for_no_control

    global_elements[idx] = new_arrow

    # Обновляем все ссылки на старую стрелку
    try:
        from ui import ui_manager
        # Обновляем arrow_bindings
        for btn, arr in ui_manager.arrow_bindings.items():
            if arr == old_arrow:
                ui_manager.arrow_bindings[btn] = new_arrow
                print(f"[transform_arrow] Обновлена привязка: кнопка {btn} -> {new_arrow.__class__.__name__}")
        
        # Обновляем маршруты
        if hasattr(ui_manager, 'route_system'):
            ui_manager.route_system.update_arrow_element(old_arrow.name, new_arrow)
        if hasattr(ui_manager, 'full_route_system'):
            ui_manager.full_route_system.update_arrow_element(old_arrow.name, new_arrow)
    except:
        pass
        
    if text_x is not None and text_y is not None and show_name and name:
        new_arrow.text_x = text_x
        new_arrow.text_y = text_y
        new_arrow.redraw()
        
    print(f"[transform_arrow] Заменена стрелка: индекс {idx}, {old_arrow.__class__.__name__} -> {new_arrow.__class__.__name__}")

    if section and old_arrow in section.elements:
        old_idx = section.elements.index(old_arrow)
        section.elements[old_idx] = new_arrow
        section.bind_element_to_section(new_arrow)

    return new_arrow


def start_plus_animation_for_arrow(arrow):
    
    from config import root
    
    if root is None:
        return
    
    if hasattr(arrow, '_no_control_active') and arrow._no_control_active:
        print(f"[Анимация] Пропускаем PLUS анимацию — стрелка в 'Нет контроля'")
        return
    
    # Сбрасываем подсветку маршрутов для этой стрелки
    arrow_name = getattr(arrow, 'name', None)
    if arrow_name:
        clear_route_highlights_for_arrow(arrow_name)
    
    selected_class = arrow.__class__.__name__
    
    print(f"[DEBUG] start_plus_animation_for_arrow: класс={selected_class}")
    
    if selected_class not in PLUS_ANIMATION_SEQUENCES:
        print(f"[ERROR] Нет анимации для класса {selected_class}")
        print(f"[DEBUG] Доступные классы в PLUS_ANIMATION_SEQUENCES: {list(PLUS_ANIMATION_SEQUENCES.keys())}")
        return
    
    animation_sequence = PLUS_ANIMATION_SEQUENCES[selected_class]
    
    current_step = {"value": 0}
    total_steps = len(animation_sequence)
    step_duration = 1000
    
    def animation_cycle(current_arrow):
        step = current_step["value"] % total_steps
        
        if hasattr(current_arrow, '_stop_requested') and current_arrow._stop_requested:
            if current_arrow in active_animations:
                del active_animations[current_arrow]
            current_arrow.plus_animation_active = False
            current_arrow.plus_animation_id = None
            return
        
        if current_arrow not in global_elements or not current_arrow.plus_animation_active:
            if current_arrow in active_animations:
                del active_animations[current_arrow]
            return
        
        next_class = animation_sequence[step]
        hide_line = getattr(current_arrow, 'hide_line', False)
        
        # Сохраняем arrow_type перед трансформацией
        arrow_type = getattr(current_arrow, 'arrow_type', None)
        no_control_active = getattr(current_arrow, '_no_control_active', False)
        
        if current_arrow.__class__ != next_class:
            old_arrow = current_arrow
            new_arrow = transform_arrow(current_arrow, next_class, "plus")
            if new_arrow is None:
                return
            current_arrow = new_arrow
            
            # Восстанавливаем arrow_type после трансформации
            if arrow_type is not None:
                current_arrow.arrow_type = arrow_type
            if no_control_active:
                current_arrow._no_control_active = True

            if old_arrow in active_animations:
                active_animations[new_arrow] = active_animations.pop(old_arrow)
        
        # Убеждаемся, что arrow_type не изменился
        if arrow_type is not None and hasattr(current_arrow, 'arrow_type'):
            current_arrow.arrow_type = arrow_type
        if no_control_active and hasattr(current_arrow, '_no_control_active'):
            current_arrow._no_control_active = no_control_active
        
        if hasattr(current_arrow, 'arrow_type') and current_arrow.arrow_type == "minus":
            if hasattr(current_arrow, 'hide_line'):
                current_arrow.hide_line = hide_line
                if hide_line:
                    current_arrow.hide_horizontal_line()
                else:
                    current_arrow.show_horizontal_line()
        else:
            if hasattr(current_arrow, 'hide_line'):
                current_arrow.hide_line = False
                if hasattr(current_arrow, 'show_horizontal_line'):
                    current_arrow.show_horizontal_line()
        
        current_step["value"] += 1
        
        if hasattr(current_arrow, '_target_state') and current_arrow._target_state:
            target_state = current_arrow._target_state
            current_class_name = current_arrow.__class__.__name__
            
            # Обработка stop_on_short для режима "Нет контроля"
            if hasattr(current_arrow, '_stop_on_short') and current_arrow._stop_on_short:
                original_state = getattr(current_arrow, '_original_state_for_no_control', None)
                
                # Режим "Нет контроля": останавливаемся на Short или Copy версии
                if original_state is not None:
                    if "Short" in current_class_name or "Copy" in current_class_name:
                        print(f"[DEBUG] Анимация 'Нет контроля': остановка на Short/Copy (шаг {current_step['value']})")
                        current_arrow._stop_requested = True
                        callback = getattr(current_arrow, '_animation_callback', None)
                        if callback:
                            if current_arrow.section:
                                try:
                                    current_arrow.section.reset_color()
                                except Exception as e:
                                    print(f"[ERROR] reset_color: {e}")
                            current_arrow._animation_callback = None
                            callback(current_arrow, target_state)
                        if current_arrow in active_animations:
                            del active_animations[current_arrow]
                        current_arrow.plus_animation_active = False
                        return
                # Обычный stop_on_short
                elif "Short" in current_class_name or "Copy" in current_class_name:
                    print(f"[DEBUG] Обычный stop_on_short: останов на Short/Copy")
                    current_arrow._stop_requested = True
                    callback = getattr(current_arrow, '_animation_callback', None)
                    if callback:
                        if current_arrow.section:
                            try:
                                current_arrow.section.reset_color()
                            except Exception as e:
                                print(f"[ERROR] reset_color: {e}")
                        current_arrow._animation_callback = None
                        callback(current_arrow, target_state)
                    if current_arrow in active_animations:
                        del active_animations[current_arrow]
                    current_arrow.plus_animation_active = False
                    return
            
            # Обычная остановка (без stop_on_short)
            if target_state == "plus":
                # Проверяем, достигли ли мы финального состояния (плюсовая стрелка)
                is_final = ("ARMUpLine" in current_class_name and 
                           "Short" not in current_class_name and 
                           "Copy" not in current_class_name)
                is_short = "Short" in current_class_name
                is_copy = "Copy" in current_class_name
                
                if is_final and not is_short and not is_copy:
                    print(f"[DEBUG] Обычная остановка: достигнута финальная плюсовая стрелка")
                    current_arrow._stop_requested = True
                    callback = getattr(current_arrow, '_animation_callback', None)
                    if callback:
                        if current_arrow.section:
                            try:
                                current_arrow.section.reset_color()
                            except Exception as e:
                                print(f"[ERROR] reset_color: {e}")
                        current_arrow._animation_callback = None
                        callback(current_arrow, target_state)
                    if current_arrow in active_animations:
                        del active_animations[current_arrow]
                    current_arrow.plus_animation_active = False
                    return
            else:  # target_state == "minus"
                # Проверяем, достигли ли мы финального состояния (минусовая стрелка)
                is_final = ("ARMLine" in current_class_name and 
                           "Short" not in current_class_name and 
                           "Copy" not in current_class_name and
                           "NoLine" not in current_class_name)
                is_short = "Short" in current_class_name
                is_copy = "Copy" in current_class_name
                
                if is_final and not is_short and not is_copy:
                    print(f"[DEBUG] Обычная остановка: достигнута финальная минусовая стрелка")
                    current_arrow._stop_requested = True
                    callback = getattr(current_arrow, '_animation_callback', None)
                    if callback:
                        if current_arrow.section:
                            try:
                                current_arrow.section.reset_color()
                            except Exception as e:
                                print(f"[ERROR] reset_color: {e}")
                        current_arrow._animation_callback = None
                        callback(current_arrow, target_state)
                    if current_arrow in active_animations:
                        del active_animations[current_arrow]
                    current_arrow.plus_animation_active = False
                    return
        
        animation_id = root.after(step_duration, lambda: animation_cycle(current_arrow))
        active_animations[current_arrow] = animation_id
        current_arrow.plus_animation_id = animation_id
    
    arrow._stop_requested = False
    arrow.plus_animation_active = True
    animation_id = root.after(0, lambda: animation_cycle(arrow))
    active_animations[arrow] = animation_id
    arrow.plus_animation_id = animation_id


def start_minus_animation_for_arrow(arrow):
    
    from config import root
    
    if root is None:
        return

    if hasattr(arrow, '_no_control_active') and arrow._no_control_active:
        print(f"[Анимация] Пропускаем MINUS анимацию — стрелка в 'Нет контроля'")
        return
    
    # Сбрасываем подсветку маршрутов для этой стрелки
    arrow_name = getattr(arrow, 'name', None)
    if arrow_name:
        clear_route_highlights_for_arrow(arrow_name)
    
    selected_class = arrow.__class__.__name__
    
    print(f"[DEBUG] start_minus_animation_for_arrow: класс={selected_class}")
    
    if selected_class not in MINUS_ANIMATION_SEQUENCES:
        print(f"[ERROR] Нет анимации для класса {selected_class}")
        print(f"[DEBUG] Доступные классы в MINUS_ANIMATION_SEQUENCES: {list(MINUS_ANIMATION_SEQUENCES.keys())}")
        return
    
    animation_sequence = MINUS_ANIMATION_SEQUENCES[selected_class]
    
    current_step = {"value": 0}
    total_steps = len(animation_sequence)
    step_duration = 1000
    
    def animation_cycle(current_arrow):
        step = current_step["value"] % total_steps
        
        if hasattr(current_arrow, '_stop_requested') and current_arrow._stop_requested:
            if current_arrow in active_animations:
                del active_animations[current_arrow]
            current_arrow.minus_animation_active = False
            current_arrow.minus_animation_id = None
            return
        
        if current_arrow not in global_elements or not current_arrow.minus_animation_active:
            if current_arrow in active_animations:
                del active_animations[current_arrow]
            return
        
        next_class = animation_sequence[step]
        hide_line = getattr(current_arrow, 'hide_line', False)
        
        # Сохраняем arrow_type перед трансформацией
        arrow_type = getattr(current_arrow, 'arrow_type', None)
        no_control_active = getattr(current_arrow, '_no_control_active', False)
        
        if current_arrow.__class__ != next_class:
            old_arrow = current_arrow
            new_arrow = transform_arrow(current_arrow, next_class, "minus")
            if new_arrow is None:
                return
            current_arrow = new_arrow
            
            # Восстанавливаем arrow_type после трансформации
            if arrow_type is not None:
                current_arrow.arrow_type = arrow_type
            if no_control_active:
                current_arrow._no_control_active = True

            if old_arrow in active_animations:
                active_animations[new_arrow] = active_animations.pop(old_arrow)
        
        # Убеждаемся, что arrow_type не изменился
        if arrow_type is not None and hasattr(current_arrow, 'arrow_type'):
            current_arrow.arrow_type = arrow_type
        if no_control_active and hasattr(current_arrow, '_no_control_active'):
            current_arrow._no_control_active = no_control_active
        
        if hasattr(current_arrow, 'hide_line'):
            current_arrow.hide_line = hide_line
            if hide_line:
                current_arrow.hide_horizontal_line()
            else:
                current_arrow.show_horizontal_line()
        
        current_step["value"] += 1
        
        if hasattr(current_arrow, '_target_state') and current_arrow._target_state:
            target_state = current_arrow._target_state
            current_class_name = current_arrow.__class__.__name__
            
            # Обработка stop_on_short для режима "Нет контроля"
            if hasattr(current_arrow, '_stop_on_short') and current_arrow._stop_on_short:
                original_state = getattr(current_arrow, '_original_state_for_no_control', None)
                
                # Режим "Нет контроля": останавливаемся на Short или Copy версии
                if original_state is not None:
                    if "Short" in current_class_name or "Copy" in current_class_name:
                        print(f"[DEBUG] Анимация 'Нет контроля': остановка на Short/Copy (шаг {current_step['value']})")
                        current_arrow._stop_requested = True
                        callback = getattr(current_arrow, '_animation_callback', None)
                        if callback:
                            if current_arrow.section:
                                try:
                                    current_arrow.section.reset_color()
                                except Exception as e:
                                    print(f"[ERROR] reset_color: {e}")
                            current_arrow._animation_callback = None
                            callback(current_arrow, target_state)
                        if current_arrow in active_animations:
                            del active_animations[current_arrow]
                        current_arrow.minus_animation_active = False
                        return
                # Обычный stop_on_short
                elif "Short" in current_class_name or "Copy" in current_class_name:
                    print(f"[DEBUG] Обычный stop_on_short: останов на Short/Copy")
                    current_arrow._stop_requested = True
                    callback = getattr(current_arrow, '_animation_callback', None)
                    if callback:
                        if current_arrow.section:
                            try:
                                current_arrow.section.reset_color()
                            except Exception as e:
                                print(f"[ERROR] reset_color: {e}")
                        current_arrow._animation_callback = None
                        callback(current_arrow, target_state)
                    if current_arrow in active_animations:
                        del active_animations[current_arrow]
                    current_arrow.minus_animation_active = False
                    return
            
            # Обычная остановка (без stop_on_short)
            if target_state == "minus":
                # Проверяем, достигли ли мы финального состояния (минусовая стрелка)
                is_final = ("ARMLine" in current_class_name and 
                           "Short" not in current_class_name and 
                           "Copy" not in current_class_name and
                           "NoLine" not in current_class_name)
                is_short = "Short" in current_class_name
                is_copy = "Copy" in current_class_name
                
                if is_final and not is_short and not is_copy:
                    print(f"[DEBUG] Обычная остановка: достигнута финальная минусовая стрелка")
                    current_arrow._stop_requested = True
                    callback = getattr(current_arrow, '_animation_callback', None)
                    if callback:
                        if current_arrow.section:
                            try:
                                current_arrow.section.reset_color()
                            except Exception as e:
                                print(f"[ERROR] reset_color: {e}")
                        current_arrow._animation_callback = None
                        callback(current_arrow, target_state)
                    if current_arrow in active_animations:
                        del active_animations[current_arrow]
                    current_arrow.minus_animation_active = False
                    return
            else:  # target_state == "plus"
                # Проверяем, достигли ли мы финального состояния (плюсовая стрелка)
                is_final = ("ARMUpLine" in current_class_name and 
                           "Short" not in current_class_name and 
                           "Copy" not in current_class_name)
                is_short = "Short" in current_class_name
                is_copy = "Copy" in current_class_name
                
                if is_final and not is_short and not is_copy:
                    print(f"[DEBUG] Обычная остановка: достигнута финальная плюсовая стрелка")
                    current_arrow._stop_requested = True
                    callback = getattr(current_arrow, '_animation_callback', None)
                    if callback:
                        if current_arrow.section:
                            try:
                                current_arrow.section.reset_color()
                            except Exception as e:
                                print(f"[ERROR] reset_color: {e}")
                        current_arrow._animation_callback = None
                        callback(current_arrow, target_state)
                    if current_arrow in active_animations:
                        del active_animations[current_arrow]
                    current_arrow.minus_animation_active = False
                    return
        
        animation_id = root.after(step_duration, lambda: animation_cycle(current_arrow))
        active_animations[current_arrow] = animation_id
        current_arrow.minus_animation_id = animation_id
    
    arrow._stop_requested = False
    arrow.minus_animation_active = True
    animation_id = root.after(0, lambda: animation_cycle(arrow))
    active_animations[arrow] = animation_id
    arrow.minus_animation_id = animation_id


def stop_animation_for_arrow(arrow):
    from config import root
    
    if arrow in active_animations:
        animation_id = active_animations[arrow]
        if root:
            try:
                root.after_cancel(animation_id)
            except:
                pass
        if arrow in active_animations:
            del active_animations[arrow]
        
        arrow.minus_animation_active = False
        arrow.plus_animation_active = False
        arrow.minus_animation_id = None
        arrow.plus_animation_id = None
    
    if hasattr(arrow, '_stop_requested'):
        arrow._stop_requested = False
    if hasattr(arrow, '_target_state'):
        arrow._target_state = None
    if hasattr(arrow, '_animation_callback'):
        arrow._animation_callback = None
    if hasattr(arrow, '_stop_on_short'):
        arrow._stop_on_short = False
    if hasattr(arrow, '_original_state_for_no_control'):
        arrow._original_state_for_no_control = None


def animate_arrow_to_state(arrow, target_state, callback=None, stop_on_short=False):
   
    from config import root
    
    if root is None:
        return
    
    if hasattr(arrow, '_no_control_active') and arrow._no_control_active:
        print(f"[Анимация] Пропускаем анимацию — стрелка в 'Нет контроля'")
        # Возвращаем текущее состояние стрелки
        current_state = getattr(arrow, 'arrow_type', target_state)
        if callback:
            callback(arrow, current_state)
        return
    
    # Сбрасываем подсветку маршрутов для этой стрелки
    arrow_name = getattr(arrow, 'name', None)
    if arrow_name:
        clear_route_highlights_for_arrow(arrow_name)
    
    current_class = arrow.__class__.__name__
    
    print(f"[Анимация] {current_class} -> {target_state}, stop_on_short={stop_on_short}")
    
    # Определяем текущее состояние ПО arrow_type, НЕ по классу!
    current_state = getattr(arrow, 'arrow_type', None)
    
    # Fallback: если arrow_type не задан, определяем по имени класса
    if current_state is None:
        if "ARMUpLine" in current_class:
            current_state = "plus"
        elif "ARMLine" in current_class:
            current_state = "minus"
        elif "Plus" in current_class or "Up" in current_class:
            current_state = "plus"
        elif "Minus" in current_class or "Down" in current_class:
            current_state = "minus"
        else:
            current_state = None
    
    is_short = "Short" in current_class or "Copy" in current_class
    
    print(f"[Анимация] Текущий arrow_type: {current_state}, цель: {target_state}, is_short={is_short}")
    
    # Для режима "Нет контроля" - пропускаем оптимизацию Short стрелки
    if stop_on_short and getattr(arrow, '_original_state_for_no_control', None):
        pass
    elif is_short and not stop_on_short:
        short_state = getattr(arrow, 'arrow_type', None)
        if short_state is None:
            if "ARMUpLine" in current_class:
                short_state = "plus"
            else:
                short_state = "minus"
        
        print(f"[Анимация] Short стрелка, short_state={short_state}, цель={target_state}")
        
        if target_state == short_state:
            if target_state == "plus":
                if "UpLeft" in current_class:
                    final_class = ARMUpLineUpLeft
                elif "UpRight" in current_class:
                    final_class = ARMUpLineUpRight
                elif "DownLeft" in current_class:
                    final_class = ARMUpLineDownLeft
                else:
                    final_class = ARMUpLineDownRight
            else:
                if "UpLeft" in current_class:
                    final_class = ARMLineUpLeft
                elif "UpRight" in current_class:
                    final_class = ARMLineUpRight
                elif "DownLeft" in current_class:
                    final_class = ARMLineDownLeft
                else:
                    final_class = ARMLineDownRight
        else:
            if target_state == "plus":
                if "UpLeft" in current_class:
                    final_class = ARMUpLineUpLeft
                elif "UpRight" in current_class:
                    final_class = ARMUpLineUpRight
                elif "DownLeft" in current_class:
                    final_class = ARMUpLineDownLeft
                else:
                    final_class = ARMUpLineDownRight
            else:
                if "UpLeft" in current_class:
                    final_class = ARMLineUpLeft
                elif "UpRight" in current_class:
                    final_class = ARMLineUpRight
                elif "DownLeft" in current_class:
                    final_class = ARMLineDownLeft
                else:
                    final_class = ARMLineDownRight
        
        print(f"[Анимация] Немедленная трансформация Short стрелки в {final_class.__name__ if final_class else 'None'}")
        
        if final_class and arrow.__class__ != final_class:
            new_arrow = transform_arrow(arrow, final_class, target_state)
            if new_arrow and callback:
                # Передаём arrow_type, а не визуальный класс
                final_state = getattr(new_arrow, 'arrow_type', target_state)
                callback(new_arrow, final_state)
        elif callback:
            final_state = short_state if target_state == short_state else target_state
            callback(arrow, final_state)
        return
    
    if current_state == target_state and not is_short and not stop_on_short:
        print(f"[Анимация] Уже в {target_state} (по arrow_type)")
        
        # Сбрасываем подсветку секции
        if arrow.section:
            try:
                arrow.section.reset_color()
            except Exception as e:
                print(f"[ERROR] reset_color: {e}")
        
        # Небольшая задержка, чтобы визуально было как завершение перевода
        def delayed_callback():
            if callback:
                callback(arrow, target_state)
        
        root.after(300, delayed_callback)
        return
    
    if hasattr(arrow, 'plus_animation_active') and arrow.plus_animation_active:
        stop_animation_for_arrow(arrow)
    if hasattr(arrow, 'minus_animation_active') and arrow.minus_animation_active:
        stop_animation_for_arrow(arrow)
    
    arrow._target_state = target_state
    arrow._animation_callback = callback
    arrow._stop_requested = False
    arrow._stop_on_short = stop_on_short
    
    # Сохраняем arrow_type — он НЕ меняется!
    if hasattr(arrow, 'arrow_type'):
        print(f"[Анимация] Сохраняем arrow_type: {arrow.arrow_type}")
    
    if target_state == "plus":
        start_plus_animation_for_arrow(arrow)
    else:
        start_minus_animation_for_arrow(arrow)


# НОВАЯ ФУНКЦИЯ: остановка всех анимаций для стрелки с сохранением состояния
def stop_all_animations_for_arrow(arrow, keep_no_control=False):

    from config import root
    
    if arrow in active_animations:
        animation_id = active_animations[arrow]
        if root:
            try:
                root.after_cancel(animation_id)
            except:
                pass
        if arrow in active_animations:
            del active_animations[arrow]
    
    arrow.minus_animation_active = False
    arrow.plus_animation_active = False
    arrow.minus_animation_id = None
    arrow.plus_animation_id = None
    
    if not keep_no_control:
        if hasattr(arrow, '_no_control_active'):
            arrow._no_control_active = False
        if hasattr(arrow, '_stop_requested'):
            arrow._stop_requested = False
        if hasattr(arrow, '_target_state'):
            arrow._target_state = None
        if hasattr(arrow, '_animation_callback'):
            arrow._animation_callback = None
        if hasattr(arrow, '_stop_on_short'):
            arrow._stop_on_short = False
        if hasattr(arrow, '_original_state_for_no_control'):
            arrow._original_state_for_no_control = None


# НОВАЯ ФУНКЦИЯ: установка состояния "Нет контроля" 
def set_no_control_state(arrow):

    from config import root
    
    if not arrow:
        return
    
    # Останавливаем все анимации
    stop_all_animations_for_arrow(arrow, keep_no_control=False)
    
    # Устанавливаем флаг "Нет контроля"
    arrow._no_control_active = True
    
    # Трансформируем в Short версию
    class_name = arrow.__class__.__name__
    
    short_mapping = {
        "ARMUpLineUpLeft": ARMUpLineUpLeftShort,
        "ARMUpLineUpRight": ARMUpLineUpRightShort,
        "ARMUpLineDownLeft": ARMUpLineDownLeftShort,
        "ARMUpLineDownRight": ARMUpLineDownRightShort,
        "ARMLineUpLeft": ARMUpLineUpLeftShort,
        "ARMLineUpRight": ARMUpLineUpRightShort,
        "ARMLineDownLeft": ARMUpLineDownLeftShort,
        "ARMLineDownRight": ARMUpLineDownRightShort,
    }
    
    target_class = short_mapping.get(class_name)
    if target_class and arrow.__class__ != target_class:
        print(f"[Анимация] Трансформация в Short для 'Нет контроля': {class_name} -> {target_class.__name__}")
        new_arrow = transform_arrow(arrow, target_class, "plus")
        if new_arrow:
            new_arrow._no_control_active = True
            return new_arrow
    
    return arrow


# НОВАЯ ФУНКЦИЯ: выход из состояния "Нет контроля" 
def exit_no_control_state(arrow, target_state=None):

    from config import root
    
    if not arrow:
        return
    
    if not hasattr(arrow, '_no_control_active') or not arrow._no_control_active:
        print(f"[Анимация] Стрелка не в состоянии 'Нет контроля'")
        return arrow
    
    # Снимаем флаг
    arrow._no_control_active = False
    
    # Определяем целевое состояние
    if target_state is None:
        target_state = getattr(arrow, 'arrow_type', None)
        if target_state is None:
            # По умолчанию считаем, что была минусовая стрелка (Short версия)
            target_state = "minus"
    
    # Восстанавливаем нормальное состояние
    class_name = arrow.__class__.__name__
    
    # Определяем нужный класс по состоянию и направлению
    if target_state == "plus":
        if "UpLeft" in class_name:
            final_class = ARMUpLineUpLeft
        elif "UpRight" in class_name:
            final_class = ARMUpLineUpRight
        elif "DownLeft" in class_name:
            final_class = ARMUpLineDownLeft
        else:
            final_class = ARMUpLineDownRight
    else:
        if "UpLeft" in class_name:
            final_class = ARMLineUpLeft
        elif "UpRight" in class_name:
            final_class = ARMLineUpRight
        elif "DownLeft" in class_name:
            final_class = ARMLineDownLeft
        else:
            final_class = ARMLineDownRight
    
    if arrow.__class__ != final_class:
        print(f"[Анимация] Выход из 'Нет контроля': {class_name} -> {final_class.__name__}")
        new_arrow = transform_arrow(arrow, final_class, target_state)
        if new_arrow:
            new_arrow._no_control_active = False
            return new_arrow
    
    arrow._no_control_active = False
    return arrow