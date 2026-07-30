import asyncio
from time import sleep

import threading

from logger import logger
from log_window import LogWindow

from PLC import PLC, create_station
from server import OPCUAServer


def start_log_window():

    window = LogWindow()

    logger.subscribe(window.append_log)

    window.run()

# цикл ПЛК (эмуляция scan cycle)
async def plc_cycle(plc):
    while True:
        plc.update_track_release()
        await asyncio.sleep(0.5)


async def main():

    threading.Thread(
        target=start_log_window,
        daemon=True
    ).start()


    # создаём ПЛК 
    plc = create_station()
    print(plc.devices)
    print(plc.routes)

    # запускаем цикл ПЛК 
    asyncio.create_task(plc_cycle(plc))

    # OPC UA сервер 
    opc = OPCUAServer(plc)
    await opc.init()

    logger.log("M[INFO] OPC UA сервер запущен")
    print("OPC UA сервер запущен")
    #plc.set_route("N_to_T2")



# запуск сервера 
    await opc.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        input(f"Ошибка: {e}")