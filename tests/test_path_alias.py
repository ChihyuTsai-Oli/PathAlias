"""核心行為測試。只使用暫存目錄，不碰真實資料夾。"""

import json
import os
import stat
import struct
import subprocess
import tempfile
import unittest
from unittest import mock

from path_alias.links import (
    PRIVILEGE_MESSAGE,
    SAVE_FAILED_MESSAGE,
    STATUS_MISSING,
    STATUS_OK,
    STATUS_RETARGETED,
    STATUS_TARGET_MISSING,
    STATUS_WRONG_TYPE,
    LinkError,
    can_create_symlink,
    create_and_record,
    create_directory_link,
    inspect,
    remove_directory_link,
    remove_managed,
    retry_record,
)
from path_alias.storage import StorageError, Store
from path_alias.ui import alias_from_parent, compose_alias, icon_file, live_message, preview_text
from path_alias.validation import ValidationError, paths_from_sync_info, validate_create


def _ascii_base() -> str:
    system_temp = tempfile.gettempdir()
    if all(ord(ch) < 128 for ch in system_temp):
        return system_temp
    fallback = r"C:\PathAliasTest"
    os.makedirs(fallback, exist_ok=True)
    return fallback


def _make_junction(link: str, target: str) -> None:
    completed = subprocess.run(
        ["cmd", "/c", "mklink", "/J", link, target],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise AssertionError(completed.stdout + completed.stderr)


class TempCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(dir=_ascii_base())
        self.root = self._tmp.name
        self.target = os.path.join(self.root, "原始 資料", "第二層")
        os.makedirs(self.target)
        self.alias_parent = os.path.join(self.root, "aliases")
        os.makedirs(self.alias_parent)
        self.alias = os.path.join(self.alias_parent, "Jinshi ID")
        self.config = os.path.join(self.root, "config", "config.json")
        self.store = Store(self.config)
        self.symlink_ok = can_create_symlink(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def _skip_without_symlink(self):
        if not self.symlink_ok:
            self.skipTest("這台電腦無法建立符號連結（WinError 1314），此項留待實機。")


class ValidationTests(TempCase):
    def test_chinese_source_and_spaced_alias_are_accepted(self):
        validate_create(self.target, self.alias, [])

    def test_chinese_alias_is_rejected(self):
        with self.assertRaises(ValidationError) as caught:
            validate_create(self.target, os.path.join(self.alias_parent, "金獅"), [])
        self.assertIn("English", self.assert_message(caught))

    def test_illegal_character_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_create(self.target, os.path.join(self.alias_parent, "Jinshi?"), [])

    def test_reserved_name_is_rejected(self):
        with self.assertRaises(ValidationError) as caught:
            validate_create(self.target, os.path.join(self.alias_parent, "CON.txt"), [])
        self.assertIn("reserved", caught.exception.message)

    def test_trailing_space_and_dot_are_rejected(self):
        with self.assertRaises(ValidationError):
            validate_create(self.target, self.alias + " ", [])
        with self.assertRaises(ValidationError):
            validate_create(self.target, self.alias + ".", [])

    def test_missing_target_is_rejected(self):
        missing = os.path.join(self.root, "沒有這個資料夾")
        with self.assertRaises(ValidationError):
            validate_create(missing, self.alias, [])

    def test_missing_parent_is_rejected_and_not_created(self):
        alias = os.path.join(self.root, "no-such-parent", "Name")
        with self.assertRaises(ValidationError):
            validate_create(self.target, alias, [])
        self.assertFalse(os.path.exists(os.path.dirname(alias)))

    def test_existing_directory_file_are_not_overwritten(self):
        os.mkdir(self.alias)
        with self.assertRaises(ValidationError) as occupied:
            validate_create(self.target, self.alias, [])
        self.assertIn("does not exist yet", occupied.exception.message)
        self.assertTrue(os.path.isdir(self.alias))
        os.rmdir(self.alias)
        with open(self.alias, "w", encoding="utf-8") as handle:
            handle.write("keep")
        with self.assertRaises(ValidationError):
            validate_create(self.target, self.alias, [])
        with open(self.alias, encoding="utf-8") as handle:
            self.assertEqual("keep", handle.read())

    def test_same_path_and_cycles_are_rejected(self):
        source = os.path.join(self.root, "source")
        os.makedirs(source)
        with self.assertRaises(ValidationError) as same:
            validate_create(source, source, [])
        self.assertIn("same location", same.exception.message)
        inside = os.path.join(source, "Alias")
        with self.assertRaises(ValidationError) as nested:
            validate_create(source, inside, [])
        self.assertIn("loop", nested.exception.message)
        parent = os.path.join(self.root, "links")
        os.makedirs(os.path.join(parent, "child"))
        with self.assertRaises(ValidationError) as upward:
            validate_create(os.path.join(parent, "child"), parent, [])
        self.assertIn("loop", upward.exception.message)

    def test_sync_root_is_rejected_without_naming_a_product(self):
        with self.assertRaises(ValidationError) as caught:
            validate_create(self.target, self.alias, [self.alias_parent])
        self.assertIn("synced folder", caught.exception.message)
        self.assertNotIn("Dropbox", caught.exception.message)

    def test_relative_alias_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_create(self.target, "Jinshi", [])

    def assert_message(self, caught):
        self.assertNotIn("Dropbox", caught.exception.message)
        return caught.exception.message


class SyncInfoTests(unittest.TestCase):
    def test_reads_paths_from_info_json(self):
        with tempfile.TemporaryDirectory(dir=_ascii_base()) as root:
            info = os.path.join(root, "info.json")
            with open(info, "w", encoding="utf-8") as handle:
                json.dump({"personal": {"path": os.path.join(root, "sync")}}, handle)
            self.assertEqual([os.path.join(root, "sync")], paths_from_sync_info(info))

    def test_broken_info_returns_empty(self):
        with tempfile.TemporaryDirectory(dir=_ascii_base()) as root:
            info = os.path.join(root, "info.json")
            with open(info, "w", encoding="utf-8") as handle:
                handle.write("{")
            self.assertEqual([], paths_from_sync_info(info))


class StorageTests(TempCase):
    def test_round_trip_and_reload(self):
        self.store.remember(self.alias, self.target, self.alias_parent)
        again = Store(self.config).load()
        self.assertEqual(1, again["schema_version"])
        self.assertEqual(self.alias_parent, again["last_alias_parent"])
        self.assertEqual(self.alias, again["aliases"][0]["alias_path"])
        self.assertEqual(self.target, again["aliases"][0]["target_path"])

    def test_corrupt_file_is_kept(self):
        os.makedirs(os.path.dirname(self.config))
        with open(self.config, "w", encoding="utf-8") as handle:
            handle.write("{")
        with open(self.config, "rb") as handle:
            before = handle.read()
        with self.assertRaises(StorageError):
            self.store.load()
        with self.assertRaises(StorageError):
            self.store.remember(self.alias, self.target, self.alias_parent)
        with open(self.config, "rb") as handle:
            self.assertEqual(before, handle.read())

    def test_failed_replace_keeps_original(self):
        self.store.remember(self.alias, self.target, self.alias_parent)
        with open(self.config, "rb") as handle:
            before = handle.read()
        with mock.patch("path_alias.storage.os.replace", side_effect=OSError("disk")):
            with self.assertRaises(StorageError):
                self.store.remember(os.path.join(self.alias_parent, "Other"), self.target, self.alias_parent)
        with open(self.config, "rb") as handle:
            self.assertEqual(before, handle.read())
        self.assertFalse(os.path.exists(self.config + ".tmp"))


class LinkTests(TempCase):
    def test_privilege_message(self):
        error = OSError("privilege")
        error.winerror = 1314
        with mock.patch("path_alias.links.os.symlink", side_effect=error):
            with self.assertRaises(LinkError) as caught:
                create_directory_link(self.target, self.alias)
        self.assertEqual(PRIVILEGE_MESSAGE, caught.exception.message)
        self.assertFalse(os.path.lexists(self.alias))

    def test_create_read_write_and_remove_keeps_source(self):
        self._skip_without_symlink()
        create_and_record(self.store, self.target, self.alias, [])
        through_alias = os.path.join(self.alias, "note.txt")
        with open(through_alias, "w", encoding="utf-8") as handle:
            handle.write("same")
        with open(os.path.join(self.target, "note.txt"), encoding="utf-8") as handle:
            self.assertEqual("same", handle.read())
        self.assertEqual(STATUS_OK, inspect(self.alias, self.target))
        reloaded = Store(self.config).load()
        self.assertEqual(STATUS_OK, inspect(reloaded["aliases"][0]["alias_path"], reloaded["aliases"][0]["target_path"]))
        self.assertEqual("removed", remove_managed(self.store, self.alias, self.target))
        self.assertFalse(os.path.lexists(self.alias))
        self.assertEqual("same", open(os.path.join(self.target, "note.txt"), encoding="utf-8").read())
        self.assertEqual([], Store(self.config).load()["aliases"])

    def test_remove_broken_link_leaves_no_extra_delete(self):
        self._skip_without_symlink()
        create_directory_link(self.target, self.alias)
        held = os.path.join(self.root, "held")
        os.rename(self.target, held)
        self.assertEqual(STATUS_TARGET_MISSING, inspect(self.alias, self.target))
        self.store.remember(self.alias, self.target, self.alias_parent)
        self.assertEqual("removed", remove_managed(self.store, self.alias, self.target))
        self.assertFalse(os.path.lexists(self.alias))
        self.assertTrue(os.path.isdir(held))

    def test_broken_link_occupies_the_name(self):
        self._skip_without_symlink()
        create_directory_link(self.target, self.alias)
        os.rename(self.target, os.path.join(self.root, "held"))
        os.makedirs(self.target)
        with self.assertRaises(ValidationError):
            validate_create(self.target, self.alias, [])
        self.assertTrue(os.path.lexists(self.alias))

    def test_real_directory_replacement_is_not_removed(self):
        self._skip_without_symlink()
        create_directory_link(self.target, self.alias)
        os.rmdir(self.alias)
        os.mkdir(self.alias)
        marker = os.path.join(self.alias, "keep.txt")
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write("stay")
        self.assertEqual(STATUS_WRONG_TYPE, inspect(self.alias, self.target))
        with self.assertRaises(LinkError):
            remove_directory_link(self.alias, self.target)
        self.assertTrue(os.path.isfile(marker))

    def test_junction_replacement_is_not_removed(self):
        junction_target = os.path.join(self.root, "junction-target")
        os.makedirs(junction_target)
        _make_junction(self.alias, junction_target)
        with open(os.path.join(junction_target, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("stay")
        self.assertEqual(STATUS_WRONG_TYPE, inspect(self.alias, self.target))
        with self.assertRaises(LinkError):
            remove_directory_link(self.alias, self.target)
        self.assertTrue(os.path.isfile(os.path.join(junction_target, "keep.txt")))
        self.assertTrue(os.path.lexists(self.alias))

    def test_changed_target_is_not_removed(self):
        self._skip_without_symlink()
        other = os.path.join(self.root, "其他目標")
        os.makedirs(other)
        create_directory_link(self.target, self.alias)
        os.rmdir(self.alias)
        create_directory_link(other, self.alias)
        self.assertEqual(STATUS_RETARGETED, inspect(self.alias, self.target))
        with self.assertRaises(LinkError):
            remove_directory_link(self.alias, self.target)
        self.assertTrue(os.path.lexists(self.alias))
        self.assertTrue(os.path.isdir(other))

    def test_missing_link_clears_record_only(self):
        self.store.remember(self.alias, self.target, self.alias_parent)
        self.assertEqual(STATUS_MISSING, inspect(self.alias, self.target))
        self.assertEqual("record_only", remove_managed(self.store, self.alias, self.target))
        self.assertEqual([], Store(self.config).load()["aliases"])
        self.assertTrue(os.path.isdir(self.target))

    def test_save_failure_keeps_the_link_and_retry_records_it(self):
        self._skip_without_symlink()
        with mock.patch("path_alias.storage.os.replace", side_effect=OSError("disk")):
            with self.assertRaises(LinkError) as caught:
                create_and_record(self.store, self.target, self.alias, [])
        self.assertEqual(SAVE_FAILED_MESSAGE, caught.exception.message)
        self.assertEqual(STATUS_OK, inspect(self.alias, self.target))
        self.assertFalse(os.path.exists(self.config))
        retry_record(self.store, self.alias, self.target)
        stored = Store(self.config).load()["aliases"][0]
        self.assertEqual(self.alias, stored["alias_path"])
        self.assertEqual(self.target, stored["target_path"])


class InterfaceHelperTests(unittest.TestCase):
    def test_parent_browse_does_not_create_the_leaf(self):
        with tempfile.TemporaryDirectory(dir=_ascii_base()) as root:
            parent = os.path.join(root, "parent")
            os.mkdir(parent)
            before = set(os.listdir(parent))
            chosen = alias_from_parent(parent)
            self.assertEqual(os.path.normpath(parent), chosen)
            self.assertFalse(os.path.exists(os.path.join(parent, "leaf")))
            self.assertEqual(before, set(os.listdir(parent)))

    def test_parent_without_name_asks_for_a_new_name(self):
        with tempfile.TemporaryDirectory(dir=_ascii_base()) as root:
            parent = os.path.join(root, "parent")
            source = os.path.join(root, "source")
            os.mkdir(parent)
            os.mkdir(source)
            message = live_message(source, parent, "", [])
        self.assertIn("new link name", message)
        self.assertNotIn("already exists", message)
        joined = compose_alias(parent, "U.TECH")
        self.assertTrue(joined.endswith(os.path.join("parent", "U.TECH")))
        self.assertFalse(os.path.exists(joined))

    def test_pasted_full_path_is_checked(self):
        with tempfile.TemporaryDirectory(dir=_ascii_base()) as root:
            parent = os.path.join(root, "parent")
            source = os.path.join(root, "source")
            os.mkdir(parent)
            os.mkdir(source)
            full = os.path.join(parent, "U.TECH")
            self.assertEqual(full, compose_alias(full, ""))
            message = live_message(source, full, "", [])
        self.assertEqual("Ready to create.", message)

    def test_preview_shows_direction(self):
        text = preview_text(r"D:\Alias\Jinshi", r"E:\原始")
        self.assertIn(r"D:\Alias\Jinshi", text)
        self.assertIn("→", text)
        self.assertIn(r"E:\原始", text)

    def test_icon_file_is_a_multisize_ico(self):
        path = icon_file()
        self.assertTrue(os.path.isfile(path))
        with open(path, "rb") as handle:
            reserved, kind, count = struct.unpack("<HHH", handle.read(6))
            widths = []
            for _index in range(count):
                width = struct.unpack("<B", handle.read(1))[0]
                handle.read(15)
                widths.append(width or 256)
        self.assertEqual(0, reserved)
        self.assertEqual(1, kind)
        self.assertEqual([16, 24, 32, 48, 256], widths)

    def test_product_code_does_not_recurse_delete(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        package = os.path.join(root, "path_alias")
        for name in os.listdir(package):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(package, name), encoding="utf-8") as handle:
                source = handle.read()
            self.assertNotIn("rmtree", source)
            self.assertNotIn("shell=True", source)


class ModeBits(unittest.TestCase):
    def test_directory_bit_constant_matches_stat(self):
        self.assertEqual(stat.FILE_ATTRIBUTE_DIRECTORY, 0x10)


if __name__ == "__main__":
    unittest.main()
