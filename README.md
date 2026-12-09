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

1. With Python 3 available, run `python main.py` in this folder
2. Choose the original folder
3. Enter a full pure-English alias path. The parent folder must already exist. Browse selects only that parent and does not create the final folder
4. Check that the preview reads “alias → original folder”, then create the link
5. Paste the alias path into the other program

`build.ps1` produces a portable `PathAlias.exe`. A published Release is not available yet.

## System requirements

- **Windows 10 or Windows 11**
- Creating a symbolic link may require Windows Developer Mode, or starting the program again as administrator. The program does not change that setting itself

The window is Traditional Chinese. Path names and the words Alias and Target stay in English.

## Support

- [Discussions](https://github.com/ChihyuTsai-Oli/PathAlias/discussions): ask questions and share your experience
- [Issues](https://github.com/ChihyuTsai-Oli/PathAlias/issues): report bugs or suggest improvements

Path Alias is a solo project by an architect and interior designer. AI assists with code and documentation; requirements, design decisions, and production checks stay with the author.

Response times vary with project workload.

## Related projects

- [LoopFlow｜Half-automatic 2D/3D Sync](https://github.com/ChihyuTsai-Oli/LoopFlow)
- [LoopFlow｜Rhino to Blender Sync](https://github.com/ChihyuTsai-Oli/LoopFlow_Rhino-to-Blender-Sync)
- [LoopFlow｜Rhino to Octane Sync](https://github.com/ChihyuTsai-Oli/LoopFlow_Rhino-to-Octane-Sync)
- [LoopFlow｜Rhino to MEP Sync](https://github.com/ChihyuTsai-Oli/LoopFlow_Rhino-to-MEP-Sync)
- [LoopFlow｜R2X Toolbar](https://github.com/ChihyuTsai-Oli/LoopFlow_R2X)

## License and credits

Released under the [MIT License](./LICENSE). See [CREDITS](./CREDITS.md).
