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

1. 這個資料夾已安裝 Python 3 時，執行 `python main.py`
2. 選擇原始資料夾
3. 輸入純英文的 Alias 完整路徑。上層資料夾必須已經存在；瀏覽只選上層，不會建立最末層
4. 確認預覽是「Alias → 原始資料夾」後，按建立連結
5. 把 Alias 路徑貼到其他軟體使用

免安裝的 `PathAlias.exe` 可用 `build.ps1` 產生。正式 Release 尚未提供。

## 系統需求

- **Windows 10 或 Windows 11**
- 建立符號連結時，Windows 可能要求開啟開發人員模式，或以系統管理員身分重新啟動。程式不會自行修改這項設定

介面為正體中文，路徑與按鈕中的 Alias、Target 等詞維持英文。

## 支援與回報

- [Discussions](https://github.com/ChihyuTsai-Oli/PathAlias/discussions)：提問與分享使用經驗
- [Issues](https://github.com/ChihyuTsai-Oli/PathAlias/issues)：回報錯誤或提出建議

Path Alias 是由建築及室內設計師從實際工作中發展的單人專案。程式開發與文件整理使用 AI 協助；需求、設計決策與實務驗證仍以作者本人的專業經驗為基礎。

維護與回覆速度會依工作狀況調整。

## 相關專案

- [LoopFlow｜Half-automatic 2D/3D Sync](https://github.com/ChihyuTsai-Oli/LoopFlow/blob/main/README_zh-TW.md)
- [LoopFlow｜Rhino to Blender Sync](https://github.com/ChihyuTsai-Oli/LoopFlow_Rhino-to-Blender-Sync/blob/main/README_zh-TW.md)
- [LoopFlow｜Rhino to Octane Sync](https://github.com/ChihyuTsai-Oli/LoopFlow_Rhino-to-Octane-Sync/blob/main/README_zh-TW.md)
- [LoopFlow｜Rhino to MEP Sync](https://github.com/ChihyuTsai-Oli/LoopFlow_Rhino-to-MEP-Sync/blob/main/README_zh-TW.md)
- [LoopFlow｜R2X Toolbar](https://github.com/ChihyuTsai-Oli/LoopFlow_R2X/blob/main/README_zh-TW.md)

## 授權與致謝

本專案採用 [MIT License](./LICENSE) 發布。開發背景與致謝請參考 [CREDITS](./CREDITS.md)。
