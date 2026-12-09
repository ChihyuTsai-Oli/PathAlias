"""建立前的路徑檢查。這裡不建立、不刪除任何檔案。"""

import json
import os

_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_ILLEGAL = set('<>:"|?*')


class ValidationError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def is_full_absolute(path: str) -> bool:
    """磁碟機路徑或 UNC 才算完整絕對路徑。"""
    if not path or not os.path.isabs(path):
        return False
    drive, _rest = os.path.splitdrive(path)
    if drive:
        return True
    return path.startswith("\\\\")


def _components(path: str):
    _drive, rest = os.path.splitdrive(os.path.normpath(path))
    rest = rest.strip("\\/")
    if not rest:
        return []
    return [part for part in rest.replace("/", "\\").split("\\") if part != ""]


def validate_alias_syntax(alias: str) -> None:
    if alias is None or alias.strip() == "":
        raise ValidationError("Enter a full alias path.")
    if any(ord(ch) > 127 for ch in alias):
        raise ValidationError("The alias path can only use English letters, numbers, and ordinary symbols.")
    if any(ord(ch) < 32 for ch in alias):
        raise ValidationError("The alias path contains a character that is not allowed.")
    if not is_full_absolute(alias):
        raise ValidationError("The alias must be a full absolute path.")
    components = _components(alias)
    if not components:
        raise ValidationError("The alias must include a link name, not only a drive.")
    for part in components:
        if part in (".", ".."):
            raise ValidationError("The alias path contains a character that is not allowed.")
        if any(ch in _ILLEGAL for ch in part):
            raise ValidationError("The alias path contains a character Windows does not allow.")
        if part.endswith(" ") or part.endswith("."):
            raise ValidationError("A folder name in the alias cannot end with a space or a period.")
        stem = part.split(".", 1)[0].upper()
        if stem in _RESERVED or part.upper() in _RESERVED:
            raise ValidationError(f"The alias uses a reserved Windows name: {part}")


def comparable(path: str) -> str:
    """依 Windows 大小寫正規化，並解析既有連結。"""
    absolute = os.path.abspath(path)
    resolved = os.path.realpath(absolute)
    if resolved.startswith("\\\\?\\UNC\\"):
        resolved = "\\\\" + resolved[8:]
    elif resolved.startswith("\\\\?\\"):
        resolved = resolved[4:]
    return os.path.normcase(os.path.normpath(resolved))


def is_inside(child: str, parent: str) -> bool:
    child_n = os.path.normcase(os.path.normpath(child))
    parent_n = os.path.normcase(os.path.normpath(parent))
    if child_n == parent_n:
        return False
    prefix = parent_n if parent_n.endswith("\\") else parent_n + "\\"
    return child_n.startswith(prefix)


def paths_from_sync_info(path: str):
    """從同步軟體的 info.json 取出根目錄。讀不到就當沒有。"""
    if not path or not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return []
    found = []
    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, dict) and isinstance(value.get("path"), str):
                found.append(value["path"])
    return found


def detected_sync_roots():
    """只採用本機能可靠讀到的同步根。叫不出名字的服務不猜測。"""
    roots = []
    for base in (os.environ.get("APPDATA", ""), os.environ.get("LOCALAPPDATA", "")):
        if not base:
            continue
        roots.extend(paths_from_sync_info(os.path.join(base, "Dropbox", "info.json")))
    return roots


def _under_sync_root(alias_real: str, sync_roots) -> bool:
    for root in sync_roots or []:
        if not root:
            continue
        root_real = comparable(root)
        if alias_real == root_real or is_inside(alias_real, root_real):
            return True
    return False


def validate_create(target: str, alias: str, sync_roots=None) -> None:
    if target is None or str(target).strip() == "":
        raise ValidationError("Choose the original folder.")
    target = str(target)
    alias = "" if alias is None else str(alias)
    validate_alias_syntax(alias)
    if not is_full_absolute(target):
        raise ValidationError("Use the full path of the original folder.")
    if not os.path.isdir(target):
        raise ValidationError("The original folder was not found, or it cannot be opened.")
    target_real = comparable(target)
    alias_real = comparable(alias)
    if target_real == alias_real:
        raise ValidationError("The original folder and the alias cannot be the same location.")
    if is_inside(alias_real, target_real) or is_inside(target_real, alias_real):
        raise ValidationError("This path would loop back on itself. Stopped.")
    if os.path.lexists(alias):
        raise ValidationError("This path already exists. Choose a name that does not exist yet. Nothing was overwritten.")
    parent = os.path.dirname(os.path.normpath(alias))
    if not parent or not os.path.isdir(parent):
        raise ValidationError("The parent folder of the alias does not exist. Create that parent first. This tool does not create intermediate folders.")
    if _under_sync_root(alias_real, sync_roots):
        raise ValidationError("The alias is inside a synced folder. Choose a location outside it.")
