[English Version](./README.md)

An open-source workflow automation tool developed by **蔡智聿 (Chihyu Tsai)**. [https://intro.chihyu-tsai.com](https://intro.chihyu-tsai.com)

---

# Path Alias

> 為不是純英文的資料夾建立一條純英文路徑。

有些軟體無法開啟路徑裡含有中文或其他非英文字的檔案。Path Alias 在你指定的純英文位置建立一個目錄符號連結，讓那些軟體改走這條路徑。原始資料夾維持原處，不會被搬移或複製。

這不是 `.lnk` 捷徑，也不是另一份複本。經由 Alias 修改或刪除檔案，會改到原始資料夾裡的同一份檔案。既有檔案裡已經寫死的舊路徑不會被改寫。

## 主要功能

- **建立連結** — 選擇原始資料夾，指定一條純英文的新路徑，建立目錄符號連結
- **檢查** — 建立前檢查路徑、占用、循環，以及是否落在同步資料夾裡
- **管理清單** — 在這台電腦記住已建立的連結，重新開啟時依實際檔案重新檢查狀態
- **開啟與複製** — 開啟有效的 Alias，或複製它的完整路徑給其他軟體
- **移除** — 只移除連結本身。位置若已變成一般資料夾或其他類型，則停止

## 快速開始

1. 以系統管理員身分啟動。可執行 `python main.py`，或開啟 `PathAlias.exe`
2. 選擇原始資料夾
3. **Parent folder** 只選已經存在的上層。**New link name** 輸入尚未存在的名稱。檔案總管的選擇窗不能用來新增這層名稱
4. 確認預覽是「Alias → 原始資料夾」後，按 Create link
5. 把 Alias 路徑貼到其他軟體使用

下載 [PathAlias.exe](https://github.com/ChihyuTsai-Oli/PathAlias/releases/download/v0.1.0/PathAlias.exe)（0.1.0），以系統管理員身分執行。同一支程式也可由 `build.ps1` 從原始碼重新打包。

## 刪除連結

可以在檔案總管直接刪除這個連結。刪掉的是連結本身，原始資料夾還在。不要先打開連結，再刪裡面的檔案；那樣會刪到原始資料夾裡的同一份檔案。

軟體裡的清單只是這台電腦的紀錄。檔案總管刪掉連結後，按 Refresh，狀態會變成 Link missing。再按 Remove，只清掉這筆紀錄。

## 系統需求

- **Windows 10 或 Windows 11**
- 建立符號連結必須以系統管理員身分執行。程式不會自行修改這項設定

介面為英文。

## 支援與回報

- [Discussions](https://github.com/ChihyuTsai-Oli/PathAlias/discussions)：提問與分享使用經驗
- [Issues](https://github.com/ChihyuTsai-Oli/PathAlias/issues)：回報錯誤或提出建議

維護與回覆速度會依工作狀況調整。

## 授權

本專案採用 [MIT License](./LICENSE) 發布。
