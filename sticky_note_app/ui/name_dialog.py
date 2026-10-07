"""Yeni not icin zorunlu isim penceresi.

Isim bos, gecersiz, ayrilmis (CON, NUL...) ya da mevcut bir notla ayni
olamaz; "Olustur" dugmesi gecerli bir isim girilene kadar pasif kalir ve
neden gecersiz oldugu pencerede yazar. Dogrulama mantigi Tk'den bagimsiz
storage.pages.validate_new_page_name'dedir.
"""
import tkinter as tk
from tkinter import ttk

from ..storage.pages import validate_new_page_name


class NameDialog:
    def __init__(self, parent, existing_pages, title="Yeni Not",
                 prompt="Yeni notun adı:", confirm_text="Oluştur", cancel_text="İptal",
                 colors=("#1E3A8A", "#E0F2FE", "#0F172A"), icon=None, initial=""):
        self.existing_pages = list(existing_pages)
        self.result = None
        _top_color, bg_color, text_color = colors

        self.top = tk.Toplevel(parent)
        self.top.title(title)
        if icon is not None:
            self.top.iconphoto(False, icon)
        self.top.configure(bg=bg_color)
        self.top.resizable(False, False)
        self.top.transient(parent)
        self.top.attributes("-topmost", True)
        self.top.protocol("WM_DELETE_WINDOW", self.cancel)

        frame = tk.Frame(self.top, bg=bg_color, padx=18, pady=14)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text=prompt, bg=bg_color, fg=text_color,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")

        self.var = tk.StringVar()
        self.entry = tk.Entry(frame, textvariable=self.var, width=34, font=("Segoe UI", 11),
                              relief="solid", bd=1)
        self.entry.pack(fill="x", pady=(8, 4), ipady=3)

        self.hint = tk.Label(frame, text="", bg=bg_color, fg="#B91C1C",
                             font=("Segoe UI", 9), anchor="w", justify="left")
        self.hint.pack(fill="x")

        buttons = tk.Frame(frame, bg=bg_color)
        buttons.pack(fill="x", pady=(10, 0))
        self.confirm_btn = ttk.Button(buttons, text=confirm_text, command=self.submit)
        self.confirm_btn.pack(side="right")
        ttk.Button(buttons, text=cancel_text, command=self.cancel).pack(side="right", padx=(0, 8))

        self.entry.bind("<Return>", lambda e: self.submit())
        self.top.bind("<Escape>", lambda e: self.cancel())
        self.var.trace_add("write", lambda *a: self._validate())
        self.var.set(initial)
        self.entry.select_range(0, "end")
        self._validate()
        self._center_over(parent)

    def _center_over(self, parent):
        self.top.update_idletasks()
        w, h = self.top.winfo_reqwidth(), self.top.winfo_reqheight()
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + max(20, (parent.winfo_height() - h) // 3)
        self.top.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _validate(self):
        name, error = validate_new_page_name(self.var.get(), self.existing_pages)
        self._valid_name = name
        raw = self.var.get().strip()
        if error and raw:
            self.hint.config(text=error, fg="#B91C1C")
        elif name and name != raw:
            self.hint.config(text=f"Kaydedilecek ad: {name}", fg="#475569")
        else:
            self.hint.config(text="")
        self.confirm_btn.state(["!disabled"] if name else ["disabled"])

    def submit(self):
        if self._valid_name:
            self.result = self._valid_name
            self.top.destroy()

    def cancel(self):
        self.result = None
        self.top.destroy()

    def show(self):
        """Pencereyi modal gosterir; gecerli isim ya da (iptalde) None doner."""
        self.top.grab_set()
        self.top.focus_force()
        self.entry.focus_set()
        self.top.wait_window()
        return self.result
