import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from queue import Queue


class LogWindow:

    def __init__(self):

        self.queue = Queue()

        self.root = tk.Tk()

        self.root.title("SCADA OPC UA Server")
        self.root.geometry("1000x500")

        self.text = ScrolledText(
            self.root,
            state="disabled"
        )

        self.text.pack(fill="both", expand=True)

        self.root.after(100, self.process_queue)

    def append_log(self, message):
        self.queue.put(message)

    def process_queue(self):

        while not self.queue.empty():

            message = self.queue.get()

            self.text.configure(state="normal")

            self.text.insert("end", message + "\n")

            self.text.see("end")

            self.text.configure(state="disabled")

        self.root.after(100, self.process_queue)

    def run(self):
        self.root.mainloop()