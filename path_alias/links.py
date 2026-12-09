"""目錄符號連結的建立、檢查與移除。移除只用 rmdir，不遞迴刪除。"""

import os

from path_alias.storage import StorageError
from path_alias.validation import validate_create

IO_REPARSE_TAG_SYMLINK = 0xA000000C
FILE_ATTRIBUTE_DIRECTORY = 0x10

STATUS_OK = "有效"
STATUS_TARGET_MISSING = "目標不存在或暫時不可存取"
STATUS_MISSING = "連結不存在"
STATUS_RETARGETED = "指向已變更"
STATUS_WRONG_TYPE = "類型不符"
STATUS_UNVERIFIED = "無法驗證"

PRIVILEGE_MESSAGE = (
    "權限不足，無法建立符號連結。請啟用 Windows 開發人員模式，"
    "或以系統管理員身分重新啟動後再試。這個程式不會自行修改系統設定。"
)
SAVE_FAILED_MESSAGE = "連結已經建立，但管理紀錄沒有寫入。請按「重新寫入紀錄」，不要再建立一次。"


class LinkError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _comparable_text(path: str) -> str:
    absolute = os.path.abspath(path)
    if absolute.startswith("\\\\?\\UNC\\"):
        absolute = "\\\\" + absolute[8:]
    elif absolute.startswith("\\\\?\\"):
        absolute = absolute[4:]
    return os.path.normcase(os.path.normpath(absolute))


def same_target(left: str, right: str) -> bool:
    return _comparable_text(left) == _comparable_text(right)


def is_directory_symlink(path: str) -> bool:
    try:
        info = os.lstat(path)
    except OSError:
        return False
    if getattr(info, "st_reparse_tag", None) != IO_REPARSE_TAG_SYMLINK:
        return False
    return bool(getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_DIRECTORY)


def create_directory_link(target: str, alias: str) -> None:
    try:
        os.symlink(target, alias, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            raise LinkError(PRIVILEGE_MESSAGE) from exc
        raise LinkError(f"無法建立連結：{exc}") from exc


def inspect(alias: str, expected_target: str) -> str:
    try:
        if not os.path.lexists(alias):
            return STATUS_MISSING
        if not is_directory_symlink(alias):
            return STATUS_WRONG_TYPE
        try:
            current = os.readlink(alias)
        except OSError:
            return STATUS_UNVERIFIED
        if not same_target(current, expected_target):
            return STATUS_RETARGETED
        try:
            accessible = os.path.isdir(alias)
        except OSError:
            return STATUS_UNVERIFIED
        if not accessible:
            return STATUS_TARGET_MISSING
        return STATUS_OK
    except OSError:
        return STATUS_UNVERIFIED


def verify_created(alias: str, expected_target: str) -> None:
    status = inspect(alias, expected_target)
    if status != STATUS_OK:
        raise LinkError(f"連結已建立，但驗證沒有通過（{status}）。請先檢查這個位置，不要直接再建立一次。")


def remove_directory_link(alias: str, expected_target: str) -> str:
    """回傳 removed 或 record_only。類型或指向不確定時拒絕。"""
    status = inspect(alias, expected_target)
    if status == STATUS_MISSING:
        return "record_only"
    if status not in (STATUS_OK, STATUS_TARGET_MISSING):
        raise LinkError(f"已停止移除。目前狀態是「{status}」，不會刪除這個位置的內容。")
    if not is_directory_symlink(alias):
        raise LinkError("已停止移除。這個位置已不是目錄符號連結。")
    try:
        current = os.readlink(alias)
    except OSError as exc:
        raise LinkError("已停止移除。無法再次確認連結指向。") from exc
    if not same_target(current, expected_target):
        raise LinkError("已停止移除。連結指向與紀錄不一致。")
    try:
        os.rmdir(alias)
    except OSError as exc:
        raise LinkError(f"已停止移除。無法只移除連結本身：{exc}") from exc
    return "removed"


def create_and_record(store, target: str, alias: str, sync_roots=None) -> None:
    validate_create(target, alias, sync_roots)
    create_directory_link(target, alias)
    verify_created(alias, target)
    parent = os.path.dirname(os.path.normpath(alias))
    try:
        store.remember(alias, target, parent)
    except StorageError as exc:
        raise LinkError(SAVE_FAILED_MESSAGE) from exc


def retry_record(store, alias: str, target: str) -> None:
    """只補寫管理紀錄，不再建立連結。"""
    status = inspect(alias, target)
    if status not in (STATUS_OK, STATUS_TARGET_MISSING):
        raise LinkError("這個位置與要記錄的目標不符，沒有寫入。")
    parent = os.path.dirname(os.path.normpath(alias))
    try:
        store.remember(alias, target, parent)
    except StorageError as exc:
        raise LinkError(SAVE_FAILED_MESSAGE) from exc


def remove_managed(store, alias: str, target: str) -> str:
    result = remove_directory_link(alias, target)
    try:
        store.forget(alias)
    except StorageError as exc:
        if result == "removed":
            raise LinkError("連結已經移除，但管理紀錄沒有清掉。請按重新整理後再試。") from exc
        raise LinkError("管理紀錄沒有清掉，原檔已保留。") from exc
    return result


def can_create_symlink(parent: str) -> bool:
    """在指定的暫存上層試建一次連結，用來判斷這台電腦能否實測。"""
    target = os.path.join(parent, "_symlink_probe_target")
    alias = os.path.join(parent, "_symlink_probe_alias")
    os.mkdir(target)
    try:
        os.symlink(target, alias, target_is_directory=True)
    except OSError:
        return False
    finally:
        if os.path.lexists(alias):
            try:
                os.rmdir(alias)
            except OSError:
                pass
        if os.path.isdir(target) and not os.path.islink(target):
            os.rmdir(target)
    return True
