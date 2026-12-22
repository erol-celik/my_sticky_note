# Changelog

## 1.1.1

### Fixed
- A note that cannot be read (locked or not UTF-8) was overwritten with an empty file.
- Edits made to a note in another program could be lost while the conflict question was open, or if you typed before the change was noticed.
- Right click, preview, zoom and the cut warning did not work on images after a note was reopened.
- `Ctrl+Backspace` and `Ctrl+Delete` removed wrong characters next to an image.
- Quitting from the tray logged an error.

## 1.1.0

### New
- **Every note has a name.** `+` asks for a name (empty, invalid, reserved or duplicate names are refused); on first launch the app asks for the first note's name instead of creating "Sayfa 1".
- **☰ menu** (top right): new / rename / delete note, search all notes, restore versions, restore deleted notes, export / import, sort order, hotkey, autostart, about, quit.
- **Search all notes** (`Ctrl+Shift+F`), opens the note and jumps to the matching line.
- **Restore** from automatic backups (the current text is backed up first, so a restore can be undone) and bring back deleted notes.
- **Export / import a note as a folder** (note + its images, no zip): images are no longer lost when moving a note between computers; image name clashes never overwrite existing images.
- **External change detection**: if a note is edited by another program it is reloaded; if you also have unsaved edits you are asked and the losing side is saved as a backup.
- **Sorting**: most recently modified first (default) or alphabetical.
- **Configurable global hotkey** (default is still `Alt+"`), now using Win32 `RegisterHotKey` instead of a global keyboard hook (no more antivirus keylogger warnings; the `keyboard` dependency is gone).
- **System tray icon**; the close button hides the window to the tray, "Çıkış" (tray or menu) quits.
- **Start with Windows** option (packaged `.exe` only).
- `Ctrl+N` new note.

### Fixed
- Links after inline images were highlighted at the wrong place; trailing punctuation was part of the link.
- Corrupt `settings.json` values could crash startup; off-screen window positions are pulled back.
- Deleted "Sayfa 1" reappeared; case-only renames were refused; archive/trash name collisions could overwrite data.
- Missing image files silently dropped their `[RESIM:…]` tag on the next save.
- 64-bit clipboard image copy could crash.
- Unchanged notes are no longer rewritten (fewer needless backups, accurate "last modified").
- Hotkey callbacks no longer touch Tk from another thread.
- Only one instance can run (a second launch brings the running window to the front).

## 1.0.0
- Initial version.
