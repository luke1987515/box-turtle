# word_normalize

AIC Word 報告正常化專案：把不依 Word 撰寫慣例的報告（全直接格式、無樣式語義）
轉成符合 OO 標準慣例的 docx，**外觀必須完全一樣**（判定 = effective formatting
100% 相同），之後拆 part 供 AI 獨立產出/修改再合併。

與本專案相關的前置實驗：`../docx_rebuild_ooxml/`（本目錄是其 A9 移植＋擴展版）。

## 已定案決策（2026-11-28）
1. 慣例 = OO 標準：內建樣式（Heading 1/2/3、Normal、List、Table Grid、
   Header/Footer、Title/Subtitle）為骨幹，放不下的才開自訂樣式。
   樣式「名字」符合慣例、樣式「屬性」= 原檔 effective formatting（看起來一樣）。
2. 執行粒度 = 逐範圍推進：頁首頁尾 → 封面 → 內文（每範圍獨立驗證）。
3. 角色指派 = AI 判斷 + 使用者抽樣確認（格式簇提案表待審）。
4. 目標檔先簡化 = 「骨架版」：縮減實例、保留全部格式語彙（每角色 1–3 行）；
   有意義的偏差（藍字/Pass 等）是語彙本身，不可修掉。
5. 開發流程：取原檔 → 解析 IR（JSON）→ 純 Python 產生＋雙層驗證（關鍵門）
   → 正常化 → 拆 part → 正式 PDF 為產物（PDF 只是顯示層產物，不是新主線）。

## 第 3 步關鍵門：純 Python round-trip（PASS）
- XML 層（`compare.py`）：文字節點全同（含順序）、結構 12 項計數全對齊、
  zip 28 parts 中 27 個位元組一致（唯一 DIFF = 重新生成的 document.xml）
- 渲染層（`render_compare.py`）：兩邊用同一 LibreOffice 轉 PDF，
  25/25 頁像素完全一致（mean_abs=0.0000）
- 移植修正 2 處：
  (a) parser 保留 bookmarkStart/End——TOC `PAGEREF` 引用 `_Toc*` bookmark，
      丟掉會留懸空欄位引用
  (b) generate 刪除片段重複的 `xmlns:` 宣告（root 已宣告的前綴），
      否則 document.xml 膨脹 ~6.5 倍；圖形自帶的 `a:`/`pic:` 保留

## 檔案
- `parser.py`：docx → content.json（保留 pPr/rPr/tblPr 原生 XML 片段，
  丟 proofErr/lastRenderedPageBreak）
- `generate.py`：content.json + 原始包 → rebuilt.docx（純 Python 重組
  document.xml；styles/theme/media/header/footer 原樣複用 = 同一套模板）
- `compare.py`：XML 層比對（文字/結構計數/zip parts）
- `render_compare.py`：渲染層比對（soffice → PDF → 頁數/逐頁文字/逐頁像素）

## 目標檔結構重點（2026 DVT 相容性報告版式）
- 2 sections：封面（titlePg、信紙 first-only、有一個永不顯示的死頁尾）
  + 內文（無頁首頁尾）
- 內文 = 10 張 top-level 表；最大的一張表同時裝 Revision History、測試期間、
  TOC 欄位（含 18 項快取）與第 1 章全部內容
- Heading 1/2 全在表格首列；TOC `\o "1-3" \h \z \u` 靠它們活
- 1222 段 1175 無 pStyle、1970 runs 1902 直接 rPr → 確認「未按慣例撰寫」

## 坑
- TOC `\h` 的第一個 entry 包在 `w:hyperlink` 元素裡（非段落直接 `w:r`）：
  清 TOC 快取要按「段落所有子元素」切（保留到第一個 `fldChar:separate` 為止）
- 改 document.xml 用 lxml（保 nsmap）；ElementTree 會掉 namespace 宣告
- 渲染比對兩邊必須同一引擎（同字型環境），替代字型的誤差才會相消
- 驗證三件：python-docx 可開啟、TOC cell 的 fldChar begin/end 平衡、
  簇覆蓋 diff

## 下一步
1. 正常化：IR 加語義層（pPr/rPr 解構為欄位）→ 簇→角色提案表 → 審表 →
   新 styles.xml + 重寫樣式層 → 重生成 → 雙層驗證（比對對象 = 原版）
2. 拆 part（章節表為界）+ merge（rels 合併、r:id 全域重映射）

> 實驗原始檔（內部報告）不放此 repo。
