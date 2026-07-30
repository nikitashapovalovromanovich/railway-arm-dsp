from datetime import datetime


class Logger:

    def __init__(self):
        self.callbacks = []

    def subscribe(self, callback):
        self.callbacks.append(callback)

    def log(self, message):

        timestamp = datetime.now().strftime("%H:%M:%S")

        text = f"[{timestamp}] {message}"

        print(text)

        for callback in self.callbacks:
            callback(text)


logger = Logger()