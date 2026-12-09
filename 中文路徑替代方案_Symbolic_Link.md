# OctaneRender：用 Symbolic Link 避開 Dropbox 路徑中的中文

## 已確認的原理與效果

這台電腦的 Dropbox 實際資料夾路徑含有中文。另在一個不含中文的路徑建立了**目錄符號連結**（Symbolic Link）；Windows 查到該連結的 `LinkType` 是 `SymbolicLink`，`Target` 是實際 Dropbox 資料夾，且可經由連結存取 `MD_WIKI/OctaneRender`。使用者實測：同一份 OctaneRender 檔案，經實際中文路徑無法開啟，經符號連結路徑則可以開啟。

符號連結是檔案系統層級的入口。程式讀取「連結路徑／子資料夾／檔案」時，Windows 會將存取導向原始資料夾；檔案不會因此複製一份，也不會改變 Dropbox 的實際位置。Windows 檔案總管顯示的資料夾圖示或內容視窗可能像一般捷徑，**不能只憑外觀判斷**；應以 `Get-Item` 的 `LinkType` 確認。一般 `.lnk` 捷徑不能保證程式可直接用「捷徑路徑／子資料夾／檔案」存取。

這個方法解決的是**路徑字元**問題，不保證 OctaneRender 所有場景、材質貼圖或外部參照都會自動改用新路徑；實際效果仍須以目標檔案測試。

## 給另一台電腦上的 AI：執行流程

1. 先確認 Dropbox 已同步完成，且沒有另一台電腦同時編輯同一檔案。找出該電腦**實際**的 Dropbox 資料夾；不要照抄其他電腦的磁碟代號或使用者名稱。
2. 請使用者選定一個**不含中文、目前不存在**的連結路徑，並確認其上層資料夾已存在。連結應建立在 Dropbox 資料夾**之外**，避免 Dropbox 同步這個連結本身。
3. 用 PowerShell 先檢查來源與預定連結位置。若預定位置已存在，先查明它是資料夾、捷徑、符號連結或 junction；**不要覆寫、搬移或刪除**。若發現 Dropbox 衝突副本，先由使用者決定保留版本。
4. 在 PowerShell 執行下列命令。兩個 `Read-Host` 輸入都使用該電腦的完整路徑；第二個是新連結的位置。部分 Windows 設定要求以系統管理員權限執行，或啟用開發人員模式，才能建立符號連結。若權限不足，先讓使用者選擇適合的授權方式，再重試。

```powershell
$dropboxTarget = Read-Host '請輸入這台電腦實際的 Dropbox 資料夾完整路徑'
$dropboxLink = Read-Host '請輸入要建立的不含中文之連結完整路徑'

if (-not (Test-Path -LiteralPath $dropboxTarget -PathType Container)) {
    throw '找不到實際 Dropbox 資料夾；停止。'
}
if (Test-Path -LiteralPath $dropboxLink) {
    throw '預定連結位置已存在；停止，先檢查現有項目。'
}
$linkParent = Split-Path -Path $dropboxLink -Parent
if (-not (Test-Path -LiteralPath $linkParent -PathType Container)) {
    throw '連結的上層資料夾不存在；停止。'
}

New-Item -ItemType SymbolicLink -Path $dropboxLink -Target $dropboxTarget
```

5. 建立後驗證，並把測試結果告訴使用者：

```powershell
$linkInfo = Get-Item -LiteralPath $dropboxLink -Force
$linkInfo | Select-Object FullName, LinkType, Target
Test-Path -LiteralPath (Join-Path $dropboxLink 'MD_WIKI')
```

`LinkType` 應為 `SymbolicLink`，`Target` 應指向本機實際 Dropbox 資料夾。若該 Dropbox 沒有 `MD_WIKI`，改測確實存在的子資料夾或檔案；不能把 `False` 直接解讀為連結失效。最後在 OctaneRender 透過新路徑開啟先前失敗的**同一個檔案**，確認場景及其外部資源能否正常載入。

## 使用與維護

- 每台電腦須各自建立本機符號連結；Dropbox 同步的是原始資料，不會代替其他電腦建立相同的磁碟路徑。
- OctaneRender 場景若儲存了絕對路徑，換電腦後可能仍須重新指定貼圖或外部參照。需要跨電腦使用同一場景時，應檢查這些參照與兩台電腦的連結路徑是否一致。
- 不要把符號連結當作另一份備份。經連結修改或刪除其中的檔案，會影響原始 Dropbox 資料夾中的同一檔案。
