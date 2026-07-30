import tkinter as tk
import config
import os
import sys

from arrows_plus import *
from arrows_minus import *
from signals import SingleSignal, DoubleSignal, SingleSignalMirrored, DoubleSignalMirrored
from path import PathElement
from station_label import StationLabel
from buffer_stop import BufferStop, BufferStopMirrored
from text_label import TextLabel
from clock_widget import ClockWidget
from ui import UIManager
from auto_load import get_last_schema_path
from full_route_system import FullRouteSystem, FullRoute


def get_base_path():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    else:
        return os.path.dirname(os.path.abspath(__file__))


def auto_load_schema(canvas, ui_manager):
    try:
        last_file = get_last_schema_path()
        if last_file and os.path.exists(last_file):
            from file_ops import load_schema
            load_schema(canvas, filename=last_file, auto_load=True, ui_manager=ui_manager)
            print(f"Автоматически загружена схема: {last_file}")
            return True
        else:
            exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd()
            default_schema = os.path.join(exe_dir, "ст._Шахтерская.json")
            if os.path.exists(default_schema):
                from file_ops import load_schema
                load_schema(canvas, filename=default_schema, auto_load=True, ui_manager=ui_manager)
                print(f"Автоматически загружена схема из папки с exe: {default_schema}")
                return True
    except Exception as e:
        print(f"Не удалось загрузить схему: {e}")
    return False


def set_window_to_screen(window, use_fullscreen=False):
    if use_fullscreen:
        window.attributes('-fullscreen', True)
    else:
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        window.geometry(f"{screen_width}x{screen_height}+0+0")
        try:
            window.state('zoomed')
        except:
            pass


def setup_asyncio_for_exe():
    if getattr(sys, 'frozen', False):
        os.environ['PYTHONASYNCIODEBUG'] = '0'
        try:
            import asyncio
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except Exception as e:
            print(f"Ошибка настройки asyncio: {e}")


def main():
    setup_asyncio_for_exe()
    
    config.root = tk.Tk()
    config.root.title("АРМ ДСП")
    
    set_window_to_screen(config.root, use_fullscreen=False)
    config.root.configure(bg="#2b2b2b")
    
    main_container = tk.Frame(config.root, bg="#2b2b2b")
    main_container.pack(fill=tk.BOTH, expand=True)
    
    canvas_frame = tk.Frame(main_container, bg="black")
    canvas_frame.pack(fill=tk.BOTH, expand=True)
    
    canvas = tk.Canvas(canvas_frame, bg="black", highlightthickness=0)
    canvas.pack(fill=tk.BOTH, expand=True)
    
    panel_height = max(80, int(config.root.winfo_screenheight() * 0.08))
    bottom_panel = tk.Frame(main_container, bg="#444444", height=panel_height)
    bottom_panel.pack(side="bottom", fill="x")
    bottom_panel.pack_propagate(False)
    
    config.VISUAL_OFFSETS.update({
        ARMLineDownRight: 0,
        ARMLineDownLeft: 0,
        ARMLineUpRight: 0,
        ARMLineUpLeft: 0,
        ARMLineDownRightNoLine: 0,
        ARMLineDownLeftNoLine: 0,
        ARMLineUpRightNoLine: 0,
        ARMLineUpLeftNoLine: 0,
        ARMUpLineUpLeft: -15,
        ARMUpLineUpRight: +15,
        ARMUpLineDownLeft: -15,
        ARMUpLineDownRight: +15,
        ARMUpLineUpLeftShort: -15,
        ARMUpLineUpRightShort: +15,
        ARMUpLineDownLeftShort: -15,
        ARMUpLineDownRightShort: +15,
        ARMUpLineUpLeftCopy: -15,
        ARMUpLineUpRightCopy: +15,
        ARMUpLineDownLeftCopy: -15,
        ARMUpLineDownRightCopy: +15,
        SingleSignal: 0,
        DoubleSignal: 0,
        SingleSignalMirrored: 0,
        DoubleSignalMirrored: 0,
        StationLabel: 0,
        BufferStop: 0,
        BufferStopMirrored: 0,
        TextLabel: 0,
        ClockWidget: 0,
    })
    
    ui_manager = UIManager(config.root, canvas, bottom_panel)
    
    
    ui_manager.lock_ui()
    
    config.root.after(100, lambda: auto_load_schema(canvas, ui_manager))
    
    def on_closing():
        print("[MAIN] Сохранение состояния перед закрытием...")
        if hasattr(ui_manager, 'state_manager'):
            server_running = ui_manager.connection_status

            if server_running:
                # Сервер подключён — сохраняем чтобы восстановить при следующем старте
                ui_manager.state_manager.set_server_running(True)
                ui_manager.state_manager.save_state(ui_manager, server_was_running=True)
                print("[MAIN] Состояние сохранено (сервер был запущен)")
            else:
                # Сервер не подключён — файл состояния не нужен,
                # при следующем подключении к серверу всё придёт заново
                ui_manager.state_manager.clear_state()
                print("[MAIN] Сервер не подключён — файл состояния удалён")
        config.root.destroy()
    
    config.root.protocol("WM_DELETE_WINDOW", on_closing)
    
    config.root.mainloop()


if __name__ == "__main__":
    main()