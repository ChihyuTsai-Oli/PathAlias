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

HINT = "Use a pure-English alias, and keep it outside synced folders."
ENTER_NAME = "Enter a new link name. That folder must not exist yet."
READY = "Ready to create."

BG = "#2d2d2d"
FIELD = "#3a3a3a"
FG = "#e8e8e8"


def icon_file() -> str:
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", "PathAlias.ico")


def alias_from_parent(parent: str) -> str:
    """正規化已存在的上層路徑，不建立最末層。"""
    return os.path.normpath(parent)


def compose_alias(parent: str, name: str) -> str:
    """名稱有填時組成完整路徑；沒填時保留貼上的完整路徑。"""
    parent = "" if parent is None else str(parent)
    name = "" if name is None else str(name)
    if name.strip():
        base = parent.strip().rstrip("\\/")
        if base:
            return os.path.join(os.path.normpath(base), name)
        return name
    return parent


def preview_text(alias: str, target: str) -> str:
    left = alias if alias else "(No alias yet)"
    right = target if target else "(No original folder yet)"
    return f"{left}\n    → {right}"


def live_message(target: str, parent: str, name: str, sync_roots) -> str:
    parent = "" if parent is None else str(parent)
    name = "" if name is None else str(name)
    if not target and not parent.strip() and not name.strip():
        return HINT
    if not name.strip():
        chosen = parent.strip()
        if chosen and os.path.isdir(chosen):
            return ENTER_NAME
    alias = compose_alias(parent, name)
    if not target or not alias.strip():
        return HINT
    try:
        validate_create(target, alias, sync_roots)
    except ValidationError as exc:
        return exc.message
    return READY


def apply_dark(root: tk.Tk) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=FG, fieldbackground=FIELD)
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=FG)
    style.configure("TButton", background=FIELD, foreground=FG)
    style.configure("TEntry", fieldbackground=FIELD, foreground=FG)
    style.configure("Treeview", background=FIELD, fieldbackground=FIELD, foreground=FG)
    style.configure("Treeview.Heading", background="#3f3f3f", foreground=FG)
    style.map("TButton", background=[("active", "#4a4a4a"), ("disabled", "#333333")], foreground=[("disabled", "#888888")])
    style.map("Treeview", background=[("selected", "#4a4a4a")], foreground=[("selected", FG)])
    root.configure(background=BG)


class App:
    def __init__(self, store=None, sync_roots=None):
        self.store = store or Store(default_config_path())
        self.sync_roots = detected_sync_roots() if sync_roots is None else sync_roots
        self.pending = None
        self.records = []
        self.root = tk.Tk()
        self.root.title("Path Alias")
        self.root.minsize(760, 620)
        apply_dark(self.root)
        icon = icon_file()
        if os.path.isfile(icon):
            try:
                self.root.iconbitmap(icon)
            except tk.TclError:
                pass
        self.target_var = tk.StringVar()
        self.parent_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.message_var = tk.StringVar(value=HINT)
        self._build()
        self.target_var.trace_add("write", lambda *_args: self._refresh_preview())
        self.parent_var.trace_add("write", lambda *_args: self._refresh_preview())
        self.name_var.trace_add("write", lambda *_args: self._refresh_preview())
        self._load_records()
        self._refresh_preview()

    def _build(self):
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)

        ttk.Label(frame, text="Path Alias").grid(row=0, column=0, sticky="w")
        ttk.Label(
            frame,
            text="Create a pure-English path for a folder whose path is not pure English. The original folder is not moved or copied.",
        ).grid(row=1, column=0, sticky="w", pady=(0, 8))

        ttk.Label(frame, text="Original folder").grid(row=2, column=0, sticky="w")
        target_row = ttk.Frame(frame)
        target_row.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        target_row.columnconfigure(0, weight=1)
        ttk.Entry(target_row, textvariable=self.target_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(target_row, text="Browse", command=self._browse_target).grid(row=0, column=1, padx=(8, 0))

        ttk.Label(frame, text="Parent folder").grid(row=4, column=0, sticky="w")
        parent_row = ttk.Frame(frame)
        parent_row.grid(row=5, column=0, sticky="ew")
        parent_row.columnconfigure(0, weight=1)
        ttk.Entry(parent_row, textvariable=self.parent_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(parent_row, text="Browse", command=self._browse_alias_parent).grid(row=0, column=1, padx=(8, 0))

        ttk.Label(frame, text="New link name").grid(row=6, column=0, sticky="w", pady=(8, 0))
        self.name_entry = ttk.Entry(frame, textvariable=self.name_var)
        self.name_entry.grid(row=7, column=0, sticky="ew")
        ttk.Label(
            frame,
            text="Browse selects an existing parent only. Type the new name here. The final folder is not created in the file dialog.",
        ).grid(row=8, column=0, sticky="w")

        ttk.Label(frame, text="Preview").grid(row=9, column=0, sticky="w", pady=(8, 0))
        self.preview = tk.Text(
            frame,
            height=3,
            wrap="none",
            bg=FIELD,
            fg=FG,
            insertbackground=FG,
            relief="flat",
            highlightthickness=0,
        )
        self.preview.grid(row=10, column=0, sticky="ew")
        self.preview.configure(state="disabled")
        ttk.Label(frame, textvariable=self.message_var).grid(row=11, column=0, sticky="w", pady=(4, 8))

        actions = ttk.Frame(frame)
        actions.grid(row=12, column=0, sticky="w", pady=(0, 12))
        ttk.Button(actions, text="Create link", command=self._create).pack(side="left")
        self.retry_button = ttk.Button(actions, text="Save record again", command=self._retry, state="disabled")
        self.retry_button.pack(side="left", padx=(8, 0))

        ttk.Label(frame, text="Managed links").grid(row=13, column=0, sticky="w")
        columns = ("name", "alias", "status")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        self.tree.heading("name", text="Name")
        self.tree.heading("alias", text="Alias path")
        self.tree.heading("status", text="Status")
        self.tree.column("name", width=140, stretch=False)
        self.tree.column("alias", width=380)
        self.tree.column("status", width=220, stretch=False)
        self.tree.grid(row=14, column=0, sticky="nsew", pady=(4, 8))
        frame.rowconfigure(14, weight=1)

        buttons = ttk.Frame(frame)
        buttons.grid(row=15, column=0, sticky="w")
        ttk.Button(buttons, text="Open", command=self._open).pack(side="left")
        ttk.Button(buttons, text="Copy path", command=self._copy).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Refresh", command=self._reload).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Remove", command=self._remove).pack(side="left", padx=(8, 0))

    def run(self):
        self.root.mainloop()

    def _current_alias(self) -> str:
        return compose_alias(self.parent_var.get(), self.name_var.get())

    def _set_preview(self, text: str) -> None:
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")

    def _refresh_preview(self):
        target = self.target_var.get()
        alias = self._current_alias()
        self._set_preview(preview_text(alias, target))
        self.message_var.set(live_message(target, self.parent_var.get(), self.name_var.get(), self.sync_roots))

    def _browse_target(self):
        current = self.target_var.get()
        initial = current if os.path.isdir(current) else None
        chosen = filedialog.askdirectory(title="Choose the original folder", initialdir=initial, mustexist=True)
        if chosen:
            self.target_var.set(chosen)

    def _browse_alias_parent(self):
        initial = self._alias_initial_dir()
        chosen = filedialog.askdirectory(title="Choose the alias parent folder", initialdir=initial, mustexist=True)
        if not chosen or not os.path.isdir(chosen):
            return
        self.parent_var.set(alias_from_parent(chosen))
        self.name_entry.focus_set()

    def _alias_initial_dir(self):
        parent = self.parent_var.get().strip()
        if parent and os.path.isdir(parent):
            return parent
        if parent:
            above = os.path.dirname(os.path.normpath(parent))
            if above and os.path.isdir(above):
                return above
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
            messagebox.showinfo("Path Alias", "Select a link in the list first.")
            return None
        selected_id = chosen[0]
        for record in self.records:
            if record.get("id") == selected_id:
                return record
        return None

    def _create(self):
        target = self.target_var.get()
        alias = self._current_alias()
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
        self.message_var.set("Link created.")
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
        self.message_var.set("Record saved.")
        self._load_records()

    def _open(self):
        record = self._selected()
        if record is None:
            return
        alias = record.get("alias_path", "")
        status = inspect(alias, record.get("target_path", ""))
        if status != STATUS_OK:
            messagebox.showinfo("Path Alias", f'The status is "{status}". It was not opened.')
            return
        os.startfile(alias)  # noqa: S606  使用者明示要開啟自己選的 Alias

    def _copy(self):
        record = self._selected()
        if record is None:
            return
        alias = record.get("alias_path", "")
        self.root.clipboard_clear()
        self.root.clipboard_append(alias)
        self.message_var.set("Alias path copied.")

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
            question = "The link is already gone. Only the record will be cleared. No other files will be deleted.\n\nContinue?"
        else:
            question = (
                "Only the link itself will be removed. Files in the original folder stay.\n\n"
                f"Alias\n{alias}\n\nOriginal folder\n{target}\n\nRemove it?"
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
        self.message_var.set("List updated.")


def main():
    App().run()
