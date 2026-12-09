"""本機管理紀錄。JSON 只是索引，損毀時不覆寫原檔。"""

import json
import os
import uuid
from datetime import datetime

SCHEMA = 1


class StorageError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def default_config_path() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "PathAlias", "config.json")


def empty_config() -> dict:
    return {"schema_version": SCHEMA, "last_alias_parent": "", "aliases": []}


class Store:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> dict:
        if not os.path.exists(self.path):
            return empty_config()
        try:
            with open(self.path, encoding="utf-8") as handle:
                raw = handle.read()
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError("The settings file could not be read. The original file was kept and was not overwritten.") from exc
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA:
            raise StorageError("The settings file format was not recognized. The original file was kept and was not overwritten.")
        if not isinstance(data.get("aliases"), list):
            raise StorageError("The settings file format was not recognized. The original file was kept and was not overwritten.")
        data.setdefault("last_alias_parent", "")
        return data

    def save(self, data: dict) -> None:
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        temporary = self.path + ".tmp"
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        try:
            with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        except OSError as exc:
            try:
                if os.path.exists(temporary):
                    os.remove(temporary)
            except OSError:
                pass
            raise StorageError("The settings file could not be written. The existing record was kept.") from exc

    def remember(self, alias_path: str, target_path: str, last_parent: str = "") -> dict:
        data = self.load()
        aliases = [
            item
            for item in data["aliases"]
            if os.path.normcase(item.get("alias_path", "")) != os.path.normcase(alias_path)
        ]
        aliases.append(
            {
                "id": str(uuid.uuid4()),
                "alias_path": alias_path,
                "target_path": target_path,
                "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
        )
        data["aliases"] = aliases
        if last_parent:
            data["last_alias_parent"] = last_parent
        self.save(data)
        return data

    def forget(self, alias_path: str) -> dict:
        data = self.load()
        data["aliases"] = [
            item
            for item in data["aliases"]
            if os.path.normcase(item.get("alias_path", "")) != os.path.normcase(alias_path)
        ]
        self.save(data)
        return data
