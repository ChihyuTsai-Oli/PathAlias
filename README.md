[繁體中文版](./README_zh-TW.md)

An open-source workflow automation tool developed by **蔡智聿 (Chihyu Tsai)**. [https://intro.chihyu-tsai.com](https://intro.chihyu-tsai.com)

---

# Path Alias

> Give a folder whose path is not pure English a pure-English path.

Some programs cannot open a file when the path contains Chinese or other non-English text. Path Alias creates a directory symbolic link at a pure-English location you choose, and those programs use that path instead. The original folder stays where it is. Nothing is moved or copied.

This is not a `.lnk` shortcut and not a second copy. Editing or deleting a file through the alias changes the same file in the original folder. Paths already saved inside existing files are left as they are.

## Features

- **Create link** — Pick the original folder, choose a pure-English path, and create a directory symbolic link
- **Checks** — Before creating, check the path, name conflicts, cycles, and whether the alias sits inside a synced folder
- **Managed list** — Remember links on this computer, and check their real state again each time the program opens
- **Open and copy** — Open a working alias, or copy its full path for another program
- **Remove** — Remove the link itself. If that location has become an ordinary folder or another kind of item, stop

## Quick start

1. Start as administrator. Run `python main.py`, or open `PathAlias.exe`
2. Choose the original folder
3. **Parent folder** selects an existing parent only. **New link name** is a name that does not exist yet. The file dialog cannot create that final name
4. Check that the preview reads “alias → original folder”, then choose Create link
5. Paste the alias path into the other program

Download [PathAlias.exe](https://github.com/ChihyuTsai-Oli/PathAlias/releases/download/v0.1.0/PathAlias.exe) (0.1.0) and run it as administrator. `build.ps1` can rebuild the same program from source.

## Deleting a link

The link can be deleted directly in File Explorer. That removes the link. The original folder stays. Do not open the link and delete the files inside it. That deletes the same files in the original folder.

The list in the program is only a record on this computer. After File Explorer deletes the link, choose Refresh. The status becomes Link missing. Remove then clears that record only.

## System requirements

- **Windows 10 or Windows 11**
- Creating a symbolic link requires running as administrator. The program does not change that setting itself

The window is in English.

## Support

- [Discussions](https://github.com/ChihyuTsai-Oli/PathAlias/discussions): ask questions and share your experience
- [Issues](https://github.com/ChihyuTsai-Oli/PathAlias/issues): report bugs or suggest improvements

Response times vary with project workload.

## License

Released under the [MIT License](./LICENSE).
