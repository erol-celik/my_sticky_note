# My Sticky Note

**English** · [Türkçe](README.tr.md)

A lightweight, always-on-top desktop sticky-notes app for Windows, built with Python and Tkinter. The interface is in Turkish.

![Note window with a sample to-do list](docs/images/note.png)

## Features

- Multiple notes ("pages"), each saved to its own plain-text file; every new note must be given a name (no generic "Sayfa 1" — the app asks for the first note's name on first launch)
- Global hotkey (default `Alt+"`, configurable from the menu) to show/hide the note window from anywhere
- System tray icon; the close button hides the window to the tray, "Çıkış" quits; optional "start with Windows"
- Paste and manage inline images directly in a note
- In-note search (`Ctrl+F`) and search across all notes (`Ctrl+Shift+F`)
- Automatic saving (only when text really changes) with periodic backups and safe (atomic) file writes
- Restore older versions of a note and bring back deleted notes (soft-delete: nothing is erased)
- Detects when a note is edited by another program and never silently overwrites it
- Export a note together with its images to a folder, and import it on another machine (no zip, no cloud)
- Sort notes by last modified or alphabetically; `Ctrl+N` creates a new note
- Remembers window position, size, last opened page, and zoom level (an off-screen saved position is pulled back into view)
- Single-instance: launching the app again brings the running window to the front instead of opening a second one that could overwrite your notes
- Links are highlighted correctly even after inline images, and trailing punctuation is not part of the link (Ctrl+Click opens it)
- Packaged as a single standalone `.exe` via PyInstaller (no Python install required to run it)

## Requirements

- Python 3.12+ (only needed to run from source; the packaged `.exe` needs nothing)
- Windows (the app uses Windows-specific APIs for the global hotkey and clipboard image support)
- Third-party packages used by the code (listed in `requirements.txt`):
  - [`Pillow`](https://pypi.org/project/Pillow/) (image handling)
  - [`pystray`](https://pypi.org/project/pystray/) (system tray icon)
- Development only (`requirements-dev.txt`): `pytest` and [`pyinstaller`](https://pypi.org/project/pyinstaller/) (for building the `.exe`)

## Installation

```bash
git clone https://github.com/erol-celik/my_sticky_note.git
cd my_sticky_note
pip install -r requirements.txt        # to run the app
pip install -r requirements-dev.txt    # to run the tests / build the exe
```

## Usage

Run from source:

```bash
python my_sticky_note.py
```

Press `Alt+"` (or the hotkey you chose in the ☰ menu) at any time to show or hide the note window. Everything else — new note, restore, search all notes, export/import, sorting, hotkey, autostart — is in the **☰ menu** at the top right.

Notes and images are stored under a `my_sticky_data/` folder that is created next to the script (or next to the `.exe` when packaged), so your data always travels with the app.

### Running the tests

```bash
python -m pytest
```

The GUI tests create the real app in a temporary folder, so they never touch your own `my_sticky_data/`.

### Regenerating the logo

```bash
python tools/make_icon.py
```

This redraws `assets/icon.png` and `assets/icon.ico` with Pillow.

### Building the standalone executable

```bash
pyinstaller my_sticky_note.spec
```

The resulting executable is written to `dist/my_sticky_note.exe`.

To put a shortcut on the desktop (its icon comes from the standalone `assets/icon.ico`, not from inside the exe, so Explorer never shows a blank icon):

```bash
python tools/make_shortcut.py
```

## Project structure

```
my_sticky_note.py          Entry point
my_sticky_note.spec        PyInstaller build spec
assets/                    Logo (icon.png, icon.ico)
tools/make_icon.py         Logo generator
tools/make_shortcut.py     Desktop shortcut creator
CHANGELOG.md               Version history
tests/                     pytest suite
sticky_note_app/
  app.py                   Main application class
  config.py                Colors/appearance constants, resource_path()
  logging_setup.py         Rotating file logger setup
  platform_win/            Windows-specific integrations (clipboard, hotkey, autostart, single instance, screen metrics)
  storage/                 Page/settings/backup/image/link logic (Tk-free, unit-tested)
  ui/                      Tkinter UI mixins (window, pages, text editor, images, search, hotkeys, menu, tray) and dialogs
```

## License

All rights reserved.
