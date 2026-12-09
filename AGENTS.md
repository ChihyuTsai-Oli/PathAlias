# Path Alias

獨立的 Windows 桌面工具。為不是純英文的資料夾建立純英文的目錄符號連結。不進 Rhino yak，也不改其他產品的 repo。

現行公開版是 `v0.1.0`。已發布的 tag 與 Release 不移動、不覆寫。EXE 只放在 GitHub Release，不進 Git。

## 安全

- 測試只用暫存目錄。不得對真實資料夾建立、移除或寫入測試。
- 建立只用 `os.symlink(..., target_is_directory=True)`。不用 shell。
- 不自動建立 Alias 的上層或多層資料夾，也不覆寫已存在的項目。
- 移除前必須再次確認它是目錄符號連結，且指向與紀錄一致。只用 `os.rmdir()`。禁止 `shutil.rmtree()` 與任何遞迴刪除。
- 類型或指向不確定時停止。不刪除原始資料來復原。
- 設定檔損毀時保留原檔，不靜默覆寫。
- 公開說明與介面講的是「路徑不是純英文」。不要把某個同步服務寫成產品主題。能認出的同步根仍要阻止，提示只說同步資料夾。
- 不自行修改 Windows 開發人員模式或其他系統設定。

## 模組

- `validation.py`：建立前檢查
- `links.py`：建立、驗證、移除
- `storage.py`：本機 JSON 索引
- `ui.py`：Tkinter 介面

## 測試

在 repo 根目錄執行：

```powershell
python -m unittest tests.test_path_alias
```

權限不足而無法建立符號連結時，驗證與紀錄測試仍須通過。建立與移除的實檔測試可以跳過，並在結果裡標明這台尚未驗證。
