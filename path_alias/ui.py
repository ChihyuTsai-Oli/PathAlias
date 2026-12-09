"""Tkinter 介面。檔案系統操作都交給 links 與 validation。"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from path_alias.links import (
    SAVE_FAILED_MESSAGE,
    STATUS_MISSING,
    STATUS_OK,
    LinkError,
    create_and_record,
    inspect,
    remove_managed,
    retry_record,
)
from path_alias.storage import StorageError, Store, default_config_path
from path_alias.validation import ValidationError, detected_sync_roots, validate_create

HINT = "Alias 請使用純英文路徑，並放在同步資料夾之外。"


def icon_file() -> str:
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", "PathAlias.ico")


def alias_from_parent(parent: str) -> str:
    """只組出上層路徑，不建立最末層資料夾。"""
    normalized = os.path.normpath(parent)
    if not normalized.endswith("\\"):
        normalized += "\\"
    return normalized


def preview_text(alias: str, target: str) -> str:
    left = alias if alias else "（尚未輸入 Alias）"
    right = target if target else "（尚未選擇原始資料夾）"
    return f"{left}\n    → {right}"


def live_message(target: str, alias: str, sync_roots) -> str:
    if not target or not alias:
        return HINT
    try:
        validate_create(target, alias, sync_roots)
    except ValidationError as exc:
        return exc.message
    return "可以建立。"


class App:
    def __init__(self, store=None, sync_roots=None):
        self.store = store or Store(default_config_path())
        self.sync_roots = detected_sync_roots() if sync_roots is None else sync_roots
        self.pending = None
        self.records = []
        self.root = tk.Tk()
        self.root.title("Path Alias")
        self.root.minsize(760, 560)
        icon = icon_file()
        if os.path.isfile(icon):
            try:
                self.root.iconbitmap(icon)
            except tk.TclError:
                pass
        self.target_var = tk.StringVar()
        self.alias_var = tk.StringVar()
        self.message_var = tk.StringVar(value=HINT)
        self._build()
        self.target_var.trace_add("write", lambda *_args: self._refresh_preview())
        self.alias_var.trace_add("write", lambda *_args: self._refresh_preview())
        self._load_records()
        self._refresh_preview()

    def _build(self):
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)

        ttk.Label(frame, text="Path Alias").grid(row=0, column=0, sticky="w")
        ttk.Label(
            frame,
            text="為不是純英文的資料夾建立一條純英文路徑。原始資料不會被搬移或複製。",
        ).grid(row=1, column=0, sticky="w", pady=(0, 8))

        ttk.Label(frame, text="原始資料夾").grid(row=2, column=0, sticky="w")
        target_row = ttk.Frame(frame)
        target_row.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        target_row.columnconfigure(0, weight=1)
        ttk.Entry(target_row, textvariable=self.target_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(target_row, text="瀏覽", command=self._browse_target).grid(row=0, column=1, padx=(8, 0))

        ttk.Label(frame, text="Alias 路徑（純英文）").grid(row=4, column=0, sticky="w")
        alias_row = ttk.Frame(frame)
        alias_row.grid(row=5, column=0, sticky="ew")
        alias_row.columnconfigure(0, weight=1)
        ttk.Entry(alias_row, textvariable=self.alias_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(alias_row, text="瀏覽上層", command=self._browse_alias_parent).grid(row=0, column=1, padx=(8, 0))
        ttk.Label(frame, text="瀏覽只選已存在的上層資料夾，不會建立最末層。").grid(row=6, column=0, sticky="w")

        ttk.Label(frame, text="預覽").grid(row=7, column=0, sticky="w", pady=(8, 0))
        self.preview = tk.Text(frame, height=3, wrap="none")
        self.preview.grid(row=8, column=0, sticky="ew")
        self.preview.configure(state="disabled")
        ttk.Label(frame, textvariable=self.message_var).grid(row=9, column=0, sticky="w", pady=(4, 8))

        actions = ttk.Frame(frame)
        actions.grid(row=10, column=0, sticky="w", pady=(0, 12))
        ttk.Button(actions, text="建立連結", command=self._create).pack(side="left")
        self.retry_button = ttk.Button(actions, text="重新寫入紀錄", command=self._retry, state="disabled")
        self.retry_button.pack(side="left", padx=(8, 0))

        ttk.Label(frame, text="已建立的連結").grid(row=11, column=0, sticky="w")
        columns = ("name", "alias", "status")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        self.tree.heading("name", text="名稱")
        self.tree.heading("alias", text="Alias 路徑")
        self.tree.heading("status", text="狀態")
        self.tree.column("name", width=140, stretch=False)
        self.tree.column("alias", width=420)
        self.tree.column("status", width=180, stretch=False)
        self.tree.grid(row=12, column=0, sticky="nsew", pady=(4, 8))
        frame.rowconfigure(12, weight=1)

        buttons = ttk.Frame(frame)
        buttons.grid(row=13, column=0, sticky="w")
        ttk.Button(buttons, text="開啟", command=self._open).pack(side="left")
        ttk.Button(buttons, text="複製路徑", command=self._copy).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="重新整理", command=self._reload).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="移除", command=self._remove).pack(side="left", padx=(8, 0))

    def run(self):
        self.root.mainloop()

    def _set_preview(self, text: str) -> None:
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")

    def _refresh_preview(self):
        target = self.target_var.get()
        alias = self.alias_var.get()
        self._set_preview(preview_text(alias, target))
        self.message_var.set(live_message(target, alias, self.sync_roots))

    def _browse_target(self):
        current = self.target_var.get()
        initial = current if os.path.isdir(current) else None
        chosen = filedialog.askdirectory(title="選擇原始資料夾", initialdir=initial, mustexist=True)
        if chosen:
            self.target_var.set(chosen)

    def _browse_alias_parent(self):
        initial = self._alias_initial_dir()
        chosen = filedialog.askdirectory(title="選擇 Alias 的上層資料夾", initialdir=initial, mustexist=True)
        if not chosen:
            return
        if not os.path.isdir(chosen):
            return
        self.alias_var.set(alias_from_parent(chosen))

    def _alias_initial_dir(self):
        alias = self.alias_var.get().strip()
        parent = os.path.dirname(os.path.normpath(alias)) if alias else ""
        if parent and os.path.isdir(parent):
            return parent
        try:
            remembered = self.store.load().get("last_alias_parent", "")
        except StorageError:
            remembered = ""
        if remembered and os.path.isdir(remembered):
            return remembered
        return None

    def _load_records(self):
        try:
            data = self.store.load()
        except StorageError as exc:
            self.records = []
            messagebox.showwarning("Path Alias", exc.message)
            self._fill_tree()
            return
        self.records = list(data.get("aliases", []))
        self._fill_tree()

    def _fill_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for record in self.records:
            alias = record.get("alias_path", "")
            target = record.get("target_path", "")
            status = inspect(alias, target)
            name = os.path.basename(os.path.normpath(alias)) if alias else ""
            self.tree.insert("", "end", iid=record.get("id", alias), values=(name, alias, status))

    def _selected(self):
        chosen = self.tree.selection()
        if not chosen:
            messagebox.showinfo("Path Alias", "請先在清單中選一個連結。")
            return None
        selected_id = chosen[0]
        for record in self.records:
            if record.get("id") == selected_id:
                return record
        return None

    def _create(self):
        target = self.target_var.get()
        alias = self.alias_var.get()
        try:
            create_and_record(self.store, target, alias, self.sync_roots)
        except ValidationError as exc:
            self.message_var.set(exc.message)
            messagebox.showerror("Path Alias", exc.message)
            return
        except LinkError as exc:
            self.message_var.set(exc.message)
            if exc.message == SAVE_FAILED_MESSAGE:
                self.pending = (alias, target)
                self.retry_button.configure(state="normal")
            messagebox.showerror("Path Alias", exc.message)
            return
        self.pending = None
        self.retry_button.configure(state="disabled")
        self.message_var.set("已建立連結。")
        self._load_records()

    def _retry(self):
        if not self.pending:
            return
        alias, target = self.pending
        try:
            retry_record(self.store, alias, target)
        except (LinkError, StorageError) as exc:
            message = exc.message
            self.message_var.set(message)
            messagebox.showerror("Path Alias", message)
            return
        self.pending = None
        self.retry_button.configure(state="disabled")
        self.message_var.set("已寫入管理紀錄。")
        self._load_records()

    def _open(self):
        record = self._selected()
        if record is None:
            return
        alias = record.get("alias_path", "")
        status = inspect(alias, record.get("target_path", ""))
        if status != STATUS_OK:
            messagebox.showinfo("Path Alias", f"目前狀態是「{status}」，沒有開啟。")
            return
        os.startfile(alias)  # noqa: S606  使用者明示要開啟自己選的 Alias

    def _copy(self):
        record = self._selected()
        if record is None:
            return
        alias = record.get("alias_path", "")
        self.root.clipboard_clear()
        self.root.clipboard_append(alias)
        self.message_var.set("已複製 Alias 路徑。")

    def _reload(self):
        self._load_records()

    def _remove(self):
        record = self._selected()
        if record is None:
            return
        alias = record.get("alias_path", "")
        target = record.get("target_path", "")
        status = inspect(alias, target)
        if status == STATUS_MISSING:
            question = "連結已經不在。只會清掉管理紀錄，不會刪除其他檔案。\n\n要繼續嗎？"
        else:
            question = (
                "只會移除連結本身，不會刪除原始資料夾裡的檔案。\n\n"
                f"Alias\n{alias}\n\n原始資料夾\n{target}\n\n要移除嗎？"
            )
        if not messagebox.askyesno("Path Alias", question):
            return
        try:
            remove_managed(self.store, alias, target)
        except LinkError as exc:
            self._load_records()
            messagebox.showerror("Path Alias", exc.message)
            return
        self._load_records()
        self.message_var.set("已更新清單。")


def main():
    App().run()
