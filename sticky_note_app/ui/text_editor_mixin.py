"""Metin alani: kurulum, tum Ctrl/Tab kisayollari, yakinlastirma, baglanti
vurgulama. Orijinal dosyadaki ilgili metodlarin BIREBIR AYNI tasinmis hali
(Faz 1'de eklenen Ctrl+Shift+Z duzeltmesi, Ctrl+X gorsel korumasi ve
Shift+Tab/coklu satir girinti burada, degismeden duruyor).
"""
import bisect
import re
import webbrowser
import tkinter as tk

from ..storage.links import find_links

SAVE_DEBOUNCE_MS = 400

# Icerigi degistirmeyen tuslar: gezinti ve degistiriciler.
NON_EDITING_KEYSYMS = frozenset({
    "Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next",
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
    "Caps_Lock", "Num_Lock", "Scroll_Lock", "Escape", "Insert", "Win_L", "Win_R",
})


IMAGE_MARK = "\ufffc"  # metin icindeki gorselin yerini tutar


class TextEditorMixin:
    def setup_text_area(self):
        self.text_area = tk.Text(
            self.app,
            bg=self.RENK_ALT,
            fg=self.YAZI_RENGI,
            font=("Segoe UI", self.base_font_size),
            relief="flat",
            wrap="word",
            insertbackground=self.YAZI_RENGI,
            undo=True,
            maxundo=100,
            autoseparators=True
        )
        self.text_area.pack(expand=True, fill="both", padx=12, pady=(10, 16))

        # Baglanti Ayarlari
        self.text_area.tag_config("hyperlink", foreground="#2563EB", underline=1)
        self.text_area.tag_bind("hyperlink", "<Control-Button-1>", self.open_link)
        self.text_area.tag_bind("hyperlink", "<Enter>", lambda e: self.text_area.config(cursor="hand2"))
        self.text_area.tag_bind("hyperlink", "<Leave>", lambda e: self.text_area.config(cursor="xterm"))

        self.setup_text_bindings()

    def setup_text_bindings(self):
        self.text_area.bind("<Control-BackSpace>", self.on_ctrl_backspace)
        self.text_area.bind("<Control-Delete>", self.on_ctrl_delete)
        self.text_area.bind("<Control-a>", self.select_all)
        self.text_area.bind("<Control-A>", self.select_all)
        self.text_area.bind("<Control-z>", self.on_ctrl_z)
        self.text_area.bind("<Control-Z>", self.on_ctrl_z)
        self.text_area.bind("<Control-y>", self.redo)
        self.text_area.bind("<Control-Y>", self.redo)
        self.text_area.bind("<Control-d>", self.duplicate_line)
        self.text_area.bind("<Control-D>", self.duplicate_line)
        self.text_area.bind("<Control-Shift-K>", self.delete_line)
        self.text_area.bind("<Control-Shift-k>", self.delete_line)
        self.text_area.bind("<Tab>", self.handle_tab)
        self.text_area.bind("<Shift-Tab>", self.handle_shift_tab)

        self.text_area.bind("<<Paste>>", self.on_paste)
        self.text_area.bind("<<Cut>>", self.on_cut)
        # Akilli kaydetme: <KeyRelease> yerine icerik gercekten degistiginde
        # tetiklenen <<Modified>> kullanilir (ok tuslari, Ctrl vb. diske
        # yazmaz; menuden/IME ile yapilan degisiklikler de yakalanir).
        self.text_area.bind("<<Modified>>", self.on_text_modified)
        self.text_area.bind("<MouseWheel>", self.on_mouse_wheel)
        # Ctrl+Shift+F, sayfa-ici aramanin <Control-F> (Caps Lock) baglamasindan
        # ayirt edilebilsin diye metin alanina ayrica ve daha spesifik baglanir.
        self.text_area.bind("<Control-Shift-F>", self.open_global_search)
        self.text_area.bind("<Control-Shift-f>", self.open_global_search)
        self.app.bind_all("<Control-n>", self._new_page_shortcut)
        self.app.bind_all("<Control-N>", self._new_page_shortcut)
        self.app.bind_all("<Control-s>", lambda e: self.save_notes_with_message())
        self.app.bind_all("<Control-plus>", lambda e: self.zoom_step(1.1))
        self.app.bind_all("<Control-equal>", lambda e: self.zoom_step(1.1))
        self.app.bind_all("<Control-minus>", lambda e: self.zoom_step(0.9))
        self.app.bind_all("<Control-0>", lambda e: self.apply_zoom(1.0))

    def _new_page_shortcut(self, event):
        # bind_all tum pencerelerde (acik diyaloglar dahil) tetiklenir; sadece ana pencerede calissin
        if event.widget.winfo_toplevel() is self.app:
            self.create_new_page()
        return "break"

    def highlight_links(self):
        self.text_area.tag_remove("hyperlink", "1.0", "end")

        # text_area.get() gomulu gorselleri saymaz ama Tk indeksleri her
        # gorseli 1 karakter sayar; bu yuzden duz metin ofsetlerini, dump()
        # ile elde edilen metin parcalarinin gercek Tk indekslerine esliyoruz.
        chunks = []  # (duz_metin_baslangic_ofseti, tk_indeksi)
        parts = []
        offset = 0
        for key, value, index in self.text_area.dump("1.0", "end-1c", text=True):
            chunks.append((offset, index))
            parts.append(value)
            offset += len(value)
        if not parts:
            return

        def to_index(plain_offset):
            pos = bisect.bisect_right(chunks, (plain_offset, "￿")) - 1
            start_offset, tk_index = chunks[pos]
            return f"{tk_index}+{plain_offset - start_offset}c"

        for start, end in find_links("".join(parts)):
            self.text_area.tag_add("hyperlink", to_index(start), to_index(end))

    def open_link(self, event):
        click_index = self.text_area.index(f"@{event.x},{event.y}")
        ranges = self.text_area.tag_ranges("hyperlink")
        for i in range(0, len(ranges), 2):
            if self.text_area.compare(ranges[i], "<=", click_index) and self.text_area.compare(click_index, "<=", ranges[i+1]):
                url = self.text_area.get(ranges[i], ranges[i+1]).strip()
                if not url.startswith(("http://", "https://")):
                    url = "https://" + url
                webbrowser.open(url)
                break
        return "break"

    def on_text_modified(self, event=None):
        # <<Modified>> sadece False->True gecisinde tetiklenir; sonraki
        # degisiklikleri de yakalamak icin bayrak hemen sifirlanir.
        if not self.text_area.edit_modified():
            return
        self.text_area.edit_modified(False)
        self.schedule_save()

    def schedule_save(self, delay_ms=SAVE_DEBOUNCE_MS):
        """Kaydetme + baglanti vurgulama + arama yenilemeyi geciktirir;
        art arda gelen degisikliklerde sayac sifirlanir (debounce)."""
        if self._save_job:
            self.app.after_cancel(self._save_job)
        self._save_job = self.app.after(delay_ms, self.auto_save_and_highlight)

    def on_key_release(self, event=None):
        """Duzenleme komutlarinin (Ctrl+Backspace, Tab, satir silme...)
        sonunda cagrilir. Gezinti/degistirici tuslari icerigi degistirmez,
        bu yuzden olay verilmisse ve bu tuslardan biriyse kaydetme planlanmaz."""
        if event is not None and getattr(event, "keysym", None) in NON_EDITING_KEYSYMS:
            return
        self.schedule_save()

    def _text_with_images(self, start, end):
        """`get` gorselleri atlar ama Tk indeksleri sayar; burada her gorsel bir karakterdir."""
        return "".join(
            IMAGE_MARK if kind == "image" else value
            for kind, value, _ in self.text_area.dump(start, end, text=True, image=True)
        )

    def on_ctrl_backspace(self, event):
        try:
            if self.text_area.tag_ranges(tk.SEL):
                self.text_area.delete(tk.SEL_FIRST, tk.SEL_LAST)
            else:
                insert_pos = self.text_area.index(tk.INSERT)
                line_start = self.text_area.index(f"{insert_pos} linestart")
                # Kelime silme gorselde durur; hemen onceki gorsel tek basina silinir.
                text_before = self._text_with_images(line_start, insert_pos).rsplit(IMAGE_MARK, 1)[-1]

                if not text_before:
                    if self.text_area.compare(insert_pos, ">", "1.0"):
                        self.text_area.delete(f"{insert_pos}-1c", insert_pos)
                else:
                    match = re.search(r'(?:\w+|[^\w\s]+)\s*$', text_before)
                    if match:
                        del_len = len(match.group(0))
                        self.text_area.delete(f"{insert_pos}-{del_len}c", insert_pos)
                    else:
                        match_spaces = re.search(r'\s+$', text_before)
                        if match_spaces:
                            del_len = len(match_spaces.group(0))
                            self.text_area.delete(f"{insert_pos}-{del_len}c", insert_pos)
                        else:
                            self.text_area.delete(f"{insert_pos}-1c", insert_pos)
            self.on_key_release(None)
        except Exception:
            self.logger.exception("Ctrl+Backspace isleminde hata")
        return "break"

    def on_ctrl_delete(self, event):
        try:
            if self.text_area.tag_ranges(tk.SEL):
                self.text_area.delete(tk.SEL_FIRST, tk.SEL_LAST)
            else:
                insert_pos = self.text_area.index(tk.INSERT)
                line_end = self.text_area.index(f"{insert_pos} lineend")
                text_after = self._text_with_images(insert_pos, line_end).split(IMAGE_MARK, 1)[0]

                if not text_after:
                    if self.text_area.compare(insert_pos, "<", "end-1c"):
                        self.text_area.delete(insert_pos, f"{insert_pos}+1c")
                else:
                    match = re.match(r'^\s*(?:\w+|[^\w\s]+)', text_after)
                    if match:
                        del_len = len(match.group(0))
                        self.text_area.delete(insert_pos, f"{insert_pos}+{del_len}c")
                    else:
                        self.text_area.delete(insert_pos, f"{insert_pos}+1c")
            self.on_key_release(None)
        except Exception:
            self.logger.exception("Ctrl+Delete isleminde hata")
        return "break"

    def select_all(self, event=None):
        self.text_area.tag_add(tk.SEL, "1.0", "end-1c")
        self.text_area.mark_set(tk.INSERT, "end-1c")
        self.text_area.see(tk.INSERT)
        return "break"

    def undo(self, event=None):
        try:
            self.text_area.edit_undo()
            self.on_key_release(None)
        except tk.TclError:
            pass  # geri alinacak bir sey yok, bu normal/beklenen bir durum
        return "break"

    def redo(self, event=None):
        try:
            self.text_area.edit_redo()
            self.on_key_release(None)
        except tk.TclError:
            pass  # ileri alinacak bir sey yok, bu normal/beklenen bir durum
        return "break"

    def on_ctrl_z(self, event=None):
        """Ctrl+z hem 'undo' hem (Caps Lock acikken) 'Z' olarak gelebiliyordu ve
        eskiden Ctrl+Shift+Z ile ayni zamanda cakisan iki ayri binding vardi
        (biri undo'ya biri redo'ya baglanmisti). Artik tek bir yerden, Shift
        tusunun gercekten basili olup olmadigina (event.state) bakarak karar
        veriyoruz: Shift basiliysa redo, degilse (Caps Lock dahil) undo."""
        shift_pressed = bool(event is not None and (event.state & 0x0001))
        if shift_pressed:
            return self.redo(event)
        return self.undo(event)

    def duplicate_line(self, event=None):
        try:
            if self.text_area.tag_ranges(tk.SEL):
                sel_text = self.text_area.get(tk.SEL_FIRST, tk.SEL_LAST)
                self.text_area.insert(tk.SEL_LAST, sel_text)
            else:
                insert_pos = self.text_area.index(tk.INSERT)
                line_start = self.text_area.index(f"{insert_pos} linestart")
                line_end = self.text_area.index(f"{insert_pos} lineend")
                line_text = self.text_area.get(line_start, line_end)
                self.text_area.insert(line_end, "\n" + line_text)
            self.on_key_release(None)
        except Exception:
            self.logger.exception("Satir kopyalama (Ctrl+D) isleminde hata")
        return "break"

    def delete_line(self, event=None):
        try:
            insert_pos = self.text_area.index(tk.INSERT)
            line_start = self.text_area.index(f"{insert_pos} linestart")
            line_next = self.text_area.index(f"{insert_pos}+1line linestart")
            if self.text_area.compare(line_next, "==", "end"):
                self.text_area.delete(line_start, "end-1c")
            else:
                self.text_area.delete(line_start, line_next)
            self.on_key_release(None)
        except Exception:
            self.logger.exception("Satir silme (Ctrl+Shift+K) isleminde hata")
        return "break"

    def handle_tab(self, event=None):
        try:
            if self.text_area.tag_ranges(tk.SEL):
                sel_first = self.text_area.index(tk.SEL_FIRST)
                sel_last = self.text_area.index(tk.SEL_LAST)
                first_line = int(sel_first.split(".")[0])
                last_line = int(sel_last.split(".")[0])
                last_col = int(sel_last.split(".")[1])
                if last_col == 0 and last_line > first_line:
                    last_line -= 1
                if last_line > first_line:
                    # Coklu satir secili: her satiri girintile (eski tek-satir
                    # davranisi asagida, degismeden korunuyor)
                    self._indent_lines(first_line, last_line, indent=True)
                    self.on_key_release(None)
                    return "break"
            self.text_area.insert(tk.INSERT, "    ")
            self.on_key_release(None)
        except Exception:
            self.logger.exception("Tab isleminde hata")
        return "break"

    def handle_shift_tab(self, event=None):
        try:
            if self.text_area.tag_ranges(tk.SEL):
                sel_first = self.text_area.index(tk.SEL_FIRST)
                sel_last = self.text_area.index(tk.SEL_LAST)
                first_line = int(sel_first.split(".")[0])
                last_line = int(sel_last.split(".")[0])
                last_col = int(sel_last.split(".")[1])
                if last_col == 0 and last_line > first_line:
                    last_line -= 1
            else:
                insert_pos = self.text_area.index(tk.INSERT)
                first_line = last_line = int(insert_pos.split(".")[0])
            self._indent_lines(first_line, last_line, indent=False)
            self.on_key_release(None)
        except Exception:
            self.logger.exception("Shift+Tab isleminde hata")
        return "break"

    def _indent_lines(self, first_line, last_line, indent=True):
        """Belirtilen satir araligini toplu girintiler (indent) ya da
        girintisini azaltir (dedent). Sadece Tab/Shift+Tab coklu satir
        secimlerinde kullanilir; tek satirlik eski Tab davranisina dokunmaz."""
        for line_no in range(first_line, last_line + 1):
            line_start = f"{line_no}.0"
            if indent:
                self.text_area.insert(line_start, "    ")
            else:
                line_text = self.text_area.get(line_start, f"{line_no}.end")
                if line_text.startswith("    "):
                    self.text_area.delete(line_start, f"{line_no}.4")
                elif line_text.startswith("\t"):
                    self.text_area.delete(line_start, f"{line_no}.1")
                else:
                    leading = len(line_text) - len(line_text.lstrip(" "))
                    if leading:
                        self.text_area.delete(line_start, f"{line_no}.{leading}")

    def zoom_step(self, factor):
        new_zoom = max(0.5, min(self.zoom_level * factor, 3.0))
        self.apply_zoom(new_zoom)

    def on_mouse_wheel(self, event):
        if event.state & 0x4:
            if event.delta > 0:
                self.zoom_step(1.1)
            else:
                self.zoom_step(0.9)
            return "break"

    def apply_zoom(self, new_zoom):
        self.zoom_level = new_zoom
        new_font_size = max(8, int(self.base_font_size * self.zoom_level))
        self.text_area.config(font=("Segoe UI", new_font_size))

        for img_name, info in list(self.image_info.items()):
            ranges = self.text_area.tag_ranges(info["tag"])
            if not ranges:
                continue
            img = self._load_image(info["filename"])
            if img is None:
                continue
            photo = self._make_photo(img, info["base_width"], info["base_height"], info["scale"])
            self.global_images[img_name] = photo
            # Tkinter icin index olarak etiket baslangici verilir
            self.text_area.image_configure(ranges[0], image=photo)
