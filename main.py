"""Path Alias 進入點。先宣告 DPI，再載入會建立視窗的模組。"""

import ctypes


def _enable_dpi() -> None:
    """在建立任何視窗前宣告 DPI，避免文字被放大後變糊。"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


_enable_dpi()

from path_alias.ui import main  # noqa: E402

if __name__ == "__main__":
    main()
