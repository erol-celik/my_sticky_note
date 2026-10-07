"""Uygulamanin yardimci pencereleri: surum/arsiv listesi, tum notlarda arama,
kisayol secimi. Hepsi modal; Tk'den bagimsiz mantik storage/ ve platform_win/
altinda durur.
"""
import tkinter as tk
from tkinter import ttk

from ..platform_win.hotkey import current_modifiers, describe_key, format_hotkey, is_valid_combo
from ..storage.search import search_notes

DEFAULT_COLORS = ("#1E3A8A", "#E0F2FE", "#0F172A")


class _BaseDialog:
    def __init__(self, parent, title, colors, icon, width=None):
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.bg = colors[1]
        self.fg = colors[2]
        self.accent = colors[0]
        self.top.configure(bg=self.bg)
        self.top.transient(parent)
        self.top.attributes("-topmost", True)
        if icon is not None:
            self.top.iconphoto(False, icon)
        self.top.protocol("WM_DELETE_WINDOW", self.cancel)
        self.top.bind("<Escape>", lambda e: self.cancel())
        self.result = None
        self.parent = parent

    def center(self):
        self.top.update_idletasks()
        w, h = self.top.winfo_reqwidth(), self.top.winfo_reqheight()
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() - w) // 2
        y = self.parent.winfo_rooty() + max(10, (self.parent.winfo_height() - h) // 3)
        self.top.geometry(f"+{max(0, x)}+{max(0, y)}")

    def cancel(self):
        self.result = None
        self.top.destroy()

    def show(self):
        self.center()
        self.top.grab_set()
        self.top.focus_force()
        self.top.wait_window()
        return self.result


class ListDialog(_BaseDialog):
    """Solda secenek listesi, sagda secilenin onizlemesi. Secilen sirayi (ya da None) dondurur."""

    def __init__(self, parent, title, prompt, items, confirm_text="Seç", cancel_text="Kapat",
                 colors=DEFAULT_COLORS, icon=None):
        super().__init__(parent, title, colors, icon)
        self.items = items  # [(etiket, onizleme_metni)]

        frame = tk.Frame(self.top, bg=self.bg, padx=14, pady=12)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text=prompt, bg=self.bg, fg=self.fg, font=("Segoe UI", 10, "bold"),
                 anchor="w", justify="left").pack(fill="x", pady=(0, 8))

        body = tk.Frame(frame, bg=self.bg)
        body.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(body, width=34, height=12, exportselection=False,
                                  font=("Segoe UI", 10), activestyle="none")
        self.listbox.pack(side="left", fill="y")
        for label, _preview in items:
            self.listbox.insert("end", label)
        self.preview = tk.Text(body, width=44, height=12, wrap="word", state="disabled",
                               font=("Segoe UI", 10), bg="#FFFFFF", relief="solid", bd=1)
        self.preview.pack(side="left", fill="both", expand=True, padx=(8, 0))

        buttons = tk.Frame(frame, bg=self.bg)
        buttons.pack(fill="x", pady=(10, 0))
        self.confirm_btn = ttk.Button(buttons, text=confirm_text, command=self.submit)
        self.confirm_btn.pack(side="right")
        ttk.Button(buttons, text=cancel_text, command=self.cancel).pack(side="right", padx=(0, 8))

        self.listbox.bind("<<ListboxSelect>>", lambda e: self._on_select())
        self.listbox.bind("<Double-Button-1>", lambda e: self.submit())
        self.listbox.bind("<Return>", lambda e: self.submit())
        if items:
            self.listbox.selection_set(0)
            self.listbox.focus_set()
        self._on_select()

    def _on_select(self):
        sel = self.listbox.curselection()
        self.confirm_btn.state(["!disabled"] if sel else ["disabled"])
        text = self.items[sel[0]][1] if sel else ""
        self.preview.config(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text if text.strip() else "(boş)")
        self.preview.config(state="disabled")

    def submit(self):
        sel = self.listbox.curselection()
        if sel:
            self.result = sel[0]
            self.top.destroy()


class GlobalSearchDialog(_BaseDialog):
    """Tum notlarda arama. Secilen (SearchHit, sorgu) ikilisini ya da None dondurur."""
    DEBOUNCE_MS = 200

    def __init__(self, parent, data_dir, colors=DEFAULT_COLORS, icon=None):
        super().__init__(parent, "Tüm Notlarda Ara", colors, icon)
        self.data_dir = data_dir
        self.hits = []
        self._job = None

        frame = tk.Frame(self.top, bg=self.bg, padx=14, pady=12)
        frame.pack(fill="both", expand=True)
        self.var = tk.StringVar()
        self.entry = tk.Entry(frame, textvariable=self.var, font=("Segoe UI", 11), relief="solid", bd=1)
        self.entry.pack(fill="x", ipady=3)
        self.info = tk.Label(frame, text="Aramak için yazmaya başlayın", bg=self.bg, fg="#475569",
                             font=("Segoe UI", 9), anchor="w")
        self.info.pack(fill="x", pady=(4, 4))
        self.listbox = tk.Listbox(frame, width=70, height=14, exportselection=False,
                                  font=("Segoe UI", 10), activestyle="none")
        self.listbox.pack(fill="both", expand=True)

        self.var.trace_add("write", lambda *a: self._schedule())
        self.entry.bind("<Return>", lambda e: self.submit())
        self.entry.bind("<Down>", lambda e: self._move(1))
        self.entry.bind("<Up>", lambda e: self._move(-1))
        self.listbox.bind("<Double-Button-1>", lambda e: self.submit())
        self.listbox.bind("<Return>", lambda e: self.submit())

    def _schedule(self):
        if self._job:
            self.top.after_cancel(self._job)
        self._job = self.top.after(self.DEBOUNCE_MS, self.run_search)

    def run_search(self):
        self._job = None
        query = self.var.get()
        self.hits = search_notes(self.data_dir, query)
        self.listbox.delete(0, "end")
        for hit in self.hits:
            where = "(not adı)" if hit.line_no == 0 else f"satır {hit.line_no}"
            self.listbox.insert("end", f"{hit.page}  ·  {where}  ·  {hit.text}" if hit.line_no else f"{hit.page}  ·  {where}")
        if not query.strip():
            self.info.config(text="Aramak için yazmaya başlayın")
        elif not self.hits:
            self.info.config(text="Sonuç yok")
        else:
            self.info.config(text=f"{len(self.hits)} sonuç — Enter ile aç")
            self.listbox.selection_set(0)

    def _move(self, step):
        if not self.hits:
            return "break"
        sel = self.listbox.curselection()
        idx = max(0, min(len(self.hits) - 1, (sel[0] if sel else -1) + step))
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(idx)
        self.listbox.see(idx)
        return "break"

    def submit(self):
        if self._job:  # bekleyen aramayi tamamla
            self.top.after_cancel(self._job)
            self.run_search()
        sel = self.listbox.curselection()
        if sel:
            self.result = (self.hits[sel[0]], self.var.get().strip())
            self.top.destroy()

    def show(self):
        self.entry.focus_set()
        return super().show()


class HotkeyDialog(_BaseDialog):
    """Genel kisayol secimi: kullanici istedigi kombinasyona basar.
    Sonuc: {"mods", "vk", "label"} (yeni kisayol), "default" (varsayilana don) ya da None."""

    def __init__(self, parent, current_label, colors=DEFAULT_COLORS, icon=None):
        super().__init__(parent, "Kısayolu Değiştir", colors, icon)
        self.candidate = None

        frame = tk.Frame(self.top, bg=self.bg, padx=18, pady=14)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Notları göstermek/gizlemek için yeni kısayola basın:",
                 bg=self.bg, fg=self.fg, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.display = tk.Label(frame, text=current_label, bg="#FFFFFF", fg=self.accent,
                                font=("Segoe UI", 16, "bold"), relief="solid", bd=1, width=24, pady=10)
        self.display.pack(fill="x", pady=(10, 4))
        self.hint = tk.Label(frame, text="En az bir Ctrl, Alt veya Win tuşu ile birlikte basın.",
                             bg=self.bg, fg="#475569", font=("Segoe UI", 9), anchor="w")
        self.hint.pack(fill="x")

        buttons = tk.Frame(frame, bg=self.bg)
        buttons.pack(fill="x", pady=(12, 0))
        self.save_btn = ttk.Button(buttons, text="Kaydet", command=self.submit, state="disabled")
        self.save_btn.pack(side="right")
        ttk.Button(buttons, text="İptal", command=self.cancel).pack(side="right", padx=(0, 8))
        ttk.Button(buttons, text='Varsayılan (Alt+")', command=self.use_default).pack(side="left")

        self.top.bind("<KeyPress>", self._on_key)

    def capture(self, keysym, keycode, mods):
        """Bir tus basimini degerlendirir (test edilebilsin diye Tk olayindan ayri)."""
        if not is_valid_combo(mods, keysym):
            if keysym not in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
                              "Win_L", "Win_R"):
                self.hint.config(text="Ctrl, Alt veya Win ile birlikte basmalısınız.", fg="#B91C1C")
            return
        label = format_hotkey(mods, describe_key(keysym))
        self.candidate = {"mods": mods, "vk": keycode, "label": label}
        self.display.config(text=label)
        self.hint.config(text="Kaydet'e basarak onaylayın.", fg="#475569")
        self.save_btn.state(["!disabled"])

    def _on_key(self, event):
        self.capture(event.keysym, event.keycode, current_modifiers())
        return "break"

    def submit(self):
        if self.candidate:
            self.result = self.candidate
            self.top.destroy()

    def use_default(self):
        self.result = "default"
        self.top.destroy()
