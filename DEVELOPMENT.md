# Path Alias｜開發規格書

## 1. 專案目的

開發一個 Windows 桌面工具，透過目錄符號連結（Directory Symbolic Link），為任意資料夾建立自訂的英文存取路徑，解決 OctaneRender 等軟體無法正常處理中文路徑的問題。

團隊 Dropbox 的原始資料夾結構維持不變；使用者自行管理本機路徑別名。工具不限定 Dropbox 或 OctaneRender，不修改、不搬移、不複製原始資料。

## 2. 已驗證的技術基礎

使用者已實測 Windows Symbolic Link 可讓原本因中文路徑無法開啟的 OctaneRender 檔案正常開啟。詳細背景見 `中文路徑替代方案_Symbolic_Link.md`。

本工具建立的是檔案系統層級的目錄符號連結，不是 `.lnk` 捷徑，也不是資料夾複本。第一版統一使用 Symbolic Link，不混用 Junction。

```text
Target: E:\Dropbox (團隊)\開發部\金獅段\室內設計
Alias:  D:\Alias\Jinshi_ID

D:\Alias\Jinshi_ID\Models\LivingRoom.ocs
    → E:\Dropbox (團隊)\開發部\金獅段\室內設計\Models\LivingRoom.ocs
```

兩個入口存取同一份資料。連結下方若仍有中文子資料夾或檔名，中文仍會出現在路徑中；可針對更深層資料夾另建 Alias。既有場景中的中文絕對路徑不會自動改寫。

## 3. 開發目標與技術選型

- 平台：Windows 10 / 11。
- 語言：Python 3。
- GUI：優先採 Tkinter / ttk，若有明確介面需求再評估 CustomTkinter。
- 核心：`os.symlink(target, alias, target_is_directory=True)`。
- 管理紀錄：本機 JSON，採 UTF-8。
- 打包：PyInstaller，最終提供免安裝單一 EXE。
- 介面：繁體中文與英文術語；第一版不必建立完整多語系架構。
- 不需要網路服務、帳號、Dropbox API 或背景常駐程序。

以上為建議選型，接手開發者可在不改變核心行為與安全要求的前提下調整，並記錄原因。

## 4. GUI 與操作流程

```text
Path Alias
────────────────────────────────────────────
Target Path｜原始資料夾
[ E:\Dropbox (團隊)\開發部\金獅段 ] [瀏覽]

Alias Path｜自訂連結路徑
[ D:\Alias\Jinshi ]                 [瀏覽]

Link Preview
D:\Alias\Jinshi
    → E:\Dropbox (團隊)\開發部\金獅段

[ 建立連結 ]
────────────────────────────────────────────
Managed Aliases｜已建立的連結
名稱       Alias Path        狀態
Jinshi     D:\Alias\Jinshi    有效
Taihe      D:\Alias\Taihe     目標不存在

[開啟] [複製路徑] [查看目標] [重新整理] [移除]
```

1. 選擇或貼上已存在的原始資料夾完整路徑。
2. 選擇連結的上層資料夾，輸入新連結名稱；亦可直接貼上完整 Alias 路徑。瀏覽器不可預先建立最末層資料夾。
3. 即時顯示連結方向與驗證結果。
4. 按下建立，完成後驗證連結類型及目標，再加入管理清單。
5. 使用者可從清單開啟 Alias 或複製其完整路徑，供其他軟體使用。

建議記住上次使用的 Alias 上層目錄，但不強制所有連結集中在同一磁碟。

## 5. 功能範圍

| 功能 | 規格 | 優先級 |
|---|---|---|
| Target Path | 選取、貼上原始資料夾 | P0 |
| Alias Path | 自訂完整連結路徑 | P0 |
| Preview | 顯示 Alias → Target | P0 |
| Validation | 路徑、衝突、權限與循環檢查 | P0 |
| Create Link | 建立並驗證目錄符號連結 | P0 |
| Managed Aliases | 保存及載入管理紀錄 | P0 |
| Open / Copy | 開啟 Alias、複製 Alias 路徑 | P0 |
| Status | 檢查實際連結及目標狀態 | P0 |
| Remove Link | 安全移除連結本身 | P0 |
| Import Existing | 手動加入既有 Symbolic Link | P1 |
| Open Target | 開啟原始資料夾 | P1 |
| Export / Import JSON | 備份及匯入管理清單，不自動建立連結 | P2 |

不納入第一版：批次建立、遞迴轉換中文名稱、自動改寫 Octane 場景、跨電腦同步連結、磁碟映射及檔案級連結。

## 6. 核心安全規格

### 6.1 建立前

- Target 必須是可存取的既有目錄，Alias 必須為完整絕對路徑。
- Alias 全路徑限制為 ASCII，以可靠避開中文及其他非 ASCII 字元；空格可接受。另須驗證 Windows 非法字元、保留名稱及尾端空格或句點。
- Alias 上層目錄必須已存在，不自動建立多層目錄。
- 使用 `os.path.lexists()` 或等效不追蹤連結的檢查；即使是失效的符號連結，也視為位置已被占用。
- 禁止覆寫任何既有項目，包括一般目錄、檔案、Junction、Symbolic Link。
- 禁止來源與目的相同，禁止在來源內建立指回來源的連結；比較時考慮 Windows 大小寫與既有連結解析後的實際路徑。
- Alias 應建立在 Dropbox 等同步資料夾之外。GUI 明確提示；若能可靠識別同步根目錄則阻止建立於其中，不宣稱可偵測所有同步服務。

### 6.2 建立與驗證

```python
os.symlink(target_path, alias_path, target_is_directory=True)
```

- 不使用 shell 字串拼接執行命令，避免引號、特殊字元及命令注入問題。
- 建立後使用 `os.lstat()`、`os.readlink()` 等方式確認實際連結類型與指向，並檢查可否透過 Alias 存取目標。
- 權限不足（例如 WinError 1314）時，提示使用者啟用 Windows 開發人員模式或自行以系統管理員身分重新啟動。不自行修改系統設定。
- 若建立成功但紀錄儲存失敗，明確告知實際連結已存在，提供重新加入管理清單的方法，不宣稱整個操作未發生。

### 6.3 移除

- 移除前顯示 Alias 與 Target，要求確認。
- 重新讀取檔案系統資訊，確認是目錄 Symbolic Link，且與管理紀錄的目標一致；不可只信任 JSON。
- 若位置已被替換為一般資料夾、Junction 或其他項目，拒絕移除。
- Windows 目錄符號連結使用 `os.rmdir(alias_path)` 移除連結本身，操作前再次確認類型；禁止使用 `shutil.rmtree()` 或任何遞迴刪除。
- 失效連結亦可在確認類型與原始指向後安全移除。
- 若連結已不存在，可單獨清除管理紀錄。
- 任何不確定狀況一律停止，不以刪除原始資料作為復原方式。

## 7. 狀態與資料管理

管理清單應以實際檔案系統狀態為準，JSON 僅為索引。

狀態至少區分：有效、目標不存在或暫時不可存取、連結不存在、指向已變更、類型不符、無法驗證。

建議設定檔：`%LOCALAPPDATA%\PathAlias\config.json`。免安裝 EXE 不代表設定檔必須放在 EXE 旁；第一版採使用者本機設定目錄，避免同步或寫入權限問題。

```json
{
  "schema_version": 1,
  "last_alias_parent": "D:\\Alias",
  "aliases": [
    {
      "id": "uuid",
      "alias_path": "D:\\Alias\\Jinshi",
      "target_path": "E:\\Dropbox (團隊)\\開發部\\金獅段",
      "created_at": "2026-12-09T20:30:00+08:00"
    }
  ]
}
```

狀態不作為持久化的真實依據。啟動及重新整理時重新檢查。JSON 採同目錄暫存檔加原子替換方式儲存；損毀時保留原檔並提示，不靜默覆寫。匯入紀錄不得直接建立或刪除檔案系統項目。

## 8. 建議程式結構

```text
PathAlias/
├── DEVELOPMENT.md
├── AGENTS.md
├── README.md
├── main.py
├── path_alias/
│   ├── __init__.py
│   ├── ui.py
│   ├── links.py
│   ├── validation.py
│   └── storage.py
├── tests/
├── assets/
└── build.ps1
```

GUI、檔案系統操作、驗證及設定儲存分離。維持小型工具的開發尺度，不引入不必要的框架或抽象層。核心操作應可獨立於 GUI 測試。

## 9. 測試與驗收

所有破壞性測試只使用獨立的暫存測試目錄，不使用真實 Dropbox 資料。

| 測試 | 預期結果 |
|---|---|
| 中文、空格、多層來源路徑 | 成功建立英文 Alias |
| 透過 Alias 讀寫測試檔案 | 原始目錄可看到相同變更 |
| 移除有效或失效連結 | 只移除連結，原始資料完整 |
| 既有目錄、檔案、失效連結占用 | 拒絕建立，不覆寫 |
| 連結被替換為一般目錄或 Junction | 拒絕移除 |
| 連結指向被修改 | 顯示異常，拒絕直接移除 |
| Alias 包含中文或非法字元 | 拒絕建立並說明 |
| 來源不存在、上層不存在、循環路徑 | 拒絕建立 |
| 權限不足 | 顯示可理解的錯誤及處理方式 |
| JSON 損毀或寫入失敗 | 保留資料並提示 |
| 重啟程式 | 清單恢復，狀態重新驗證 |
| 打包 EXE | 在無 Python 的 Windows 測試環境啟動 |

最終由使用者在 Windows 上以原先無法開啟的 OctaneRender 場景驗證：透過 Alias 開啟同一場景，並檢查貼圖與外部參照。若開發環境不是 Windows，須明確區分已完成的單元測試與尚待 Windows 實測的項目，不宣稱已通過實機驗收。

## 10. 開發順序與交付

1. 檢查工作區與現有檔案，建立簡明 `AGENTS.md`，記錄安全限制、模組分工及測試要求。
2. 完成核心連結建立、驗證、移除及測試。
3. 完成 JSON 管理與狀態查詢。
4. 建立 GUI 並串接核心功能。
5. 完成 Windows 實機測試、錯誤處理與介面調整。
6. 提供 PyInstaller 打包腳本、README 使用說明及可取得的測試結果；若環境允許則產出 EXE。

## 11. 給接手 AI 的指示

以本文件為開發規格，直接進行實作，而非只提供開發建議。先建立最小可用版本，再處理 P1 / P2 功能。遇到環境或權限限制時，保留可執行的原始碼、測試及打包指令，明確列出未驗證事項。

安全要求優先於便利性。不得對使用者的真實 Dropbox 路徑進行建立、移除或其他寫入測試，除非使用者另行明確授權。所有測試應先在隔離目錄完成。

授權方式、正式版本號、圖示及視覺主題尚未定案，不需阻塞 MVP 開發。
