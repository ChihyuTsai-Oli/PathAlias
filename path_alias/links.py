"""目錄符號連結的建立、檢查與移除。移除只用 rmdir，不遞迴刪除。"""

import os

from path_alias.storage import StorageError
from path_alias.validation import validate_create

IO_REPARSE_TAG_SYMLINK = 0xA000000C
FILE_ATTRIBUTE_DIRECTORY = 0x10

STATUS_OK = "Valid"
STATUS_TARGET_MISSING = "Target missing or unavailable"
STATUS_MISSING = "Link missing"
STATUS_RETARGETED = "Target changed"
STATUS_WRONG_TYPE = "Wrong type"
STATUS_UNVERIFIED = "Unable to verify"

PRIVILEGE_MESSAGE = (
    "Windows denied permission to create a symbolic link. "
    "Turn on Developer Mode, or start this program again as administrator. "
    "This program will not change that setting itself."
)
SAVE_FAILED_MESSAGE = (
    "The link was created, but the record was not saved. "
    "Choose Save record again. Do not create it again."
)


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
        raise LinkError(f"Could not create the link: {exc}") from exc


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
        raise LinkError(f"The link was created, but the check did not pass ({status}). Look at this location before trying again.")


def remove_directory_link(alias: str, expected_target: str) -> str:
    """回傳 removed 或 record_only。類型或指向不確定時拒絕。"""
    status = inspect(alias, expected_target)
    if status == STATUS_MISSING:
        return "record_only"
    if status not in (STATUS_OK, STATUS_TARGET_MISSING):
        raise LinkError(f"Removal stopped. The status is \"{status}\". Nothing at this location was deleted.")
    if not is_directory_symlink(alias):
        raise LinkError("Removal stopped. This location is no longer a directory symbolic link.")
    try:
        current = os.readlink(alias)
    except OSError as exc:
        raise LinkError("Removal stopped. The link target could not be checked again.") from exc
    if not same_target(current, expected_target):
        raise LinkError("Removal stopped. The link target does not match the record.")
    try:
        os.rmdir(alias)
    except OSError as exc:
        raise LinkError(f"Removal stopped. The link itself could not be removed: {exc}") from exc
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
        raise LinkError("This location does not match the target to record. Nothing was saved.")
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
            raise LinkError("The link was removed, but the record was not cleared. Choose Refresh and try again.") from exc
        raise LinkError("The record was not cleared. The original file was kept.") from exc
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
