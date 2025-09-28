from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class LogText(ttk.Frame):
    def __init__(self, parent: tk.Misc, height: int = 8) -> None:
        super().__init__(parent)
        self.text = tk.Text(self, height=height, wrap=tk.WORD, state=tk.NORMAL)
        yscroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.text.yview)
        self.text.configure(yscrollcommand=yscroll.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        yscroll.pack(side=tk.RIGHT, fill=tk.Y)

    def append(self, message: str) -> None:
        self.text.insert(tk.END, message)
        self.text.see(tk.END)


