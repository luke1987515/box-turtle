# word_normalize

AIC Word 報告正常化專案：把不依 Word 撰寫慣例的報告（全直接格式、無樣式語義）
轉成符合 OO 標準慣例的 docx，**外觀必須完全一樣**（判定 = effective formatting
100% 相同），之後拆 part 供 AI 獨立產出/修改再合併。

與本專案相關的前置實驗：`../docx_rebuild_ooxml/`（本目錄是其 A9 移植＋擴展版）。

## 已定案決策（2026-11-28/29）
1. 慣例 = OO 標準：內建樣式（Heading 1/2/3、Normal、List、Table Grid、
   Header/Footer、Title/Subtitle）為骨幹，放不下的才開自訂樣式。
   樣式「名字」符合慣例、樣式「屬性」= 原檔 effective formatting（看起來一樣）。
2. 執行粒度 = 逐範圍推進：頁首頁尾 → 封面 → 內文（每範圍一張審表＋中間檔獨立驗證）。
3. 角色指派 = AI 判斷 + 使用者抽樣確認；審表按範圍分三批送審。
4. 目標檔先簡化 = 「骨架版」：縮減實例、保留全部格式語彙（每角色 1–3 行）；
   有意義的偏差（藍字/Pass 等）是語彙本身，不可修掉。
5. **表格外觀（框線）全部進 table style**（B 案定案 2026-11-29）：OO 表格 UI
   的機制就是 table style，直接寫框線＝「（自訂）」病態。
6. 開發流程：取原檔 → 解析 IR（JSON）→ 純 Python 產生＋雙層驗證（關鍵門）
   → 正常化 → 拆 part → 正式 PDF 為產物（PDF 只是顯示層產物）。

## 進度（2026-11-29）

### 第 3 步關鍵門：純 Python round-trip（PASS）
- XML 層（`compare.py`）：文字節點全同（含順序）、結構 12 項計數全對齊、
  zip 28 parts 中 27 個位元組一致（唯一 DIFF = 重新生成的 document.xml）
- 渲染層（`render_compare.py`）：兩邊用同一 LibreOffice 轉 PDF，
  25/25 頁像素完全一致（mean_abs=0.0000）
- 移植修正 2 處：
  (a) parser 保留 bookmarkStart/End——TOC `PAGEREF` 引用 `_Toc*` bookmark，
      丟掉會留懸空欄位引用
  (b) generate 刪除片段重複的 `xmlns:` 宣告（root 已宣告的前綴），
      否則 document.xml 膨脹 ~6.5 倍；圖形自帶的 `a:`/`pic:` 保留

### 第 4 步正常化：範圍 1+2+3 全部完成（2026-11-29，雙端驗證 PASS）
驗證三門：結構（72 bookmarks／19 fldChar 平衡）＋ LO A/B 25/25 頁像素零差異
＋ Word 2010 轉出 20 頁、正規化字元 20/20 頁與官方 PDF 相同（字元比對一律
空白折疊後——官方 PDF 有 1 個既有空白差異）。

- 範圍 1（頁首頁尾）：footer2 © 段 → pStyle=Footer＋補償 snapToGrid=1
  → `cd261127a9_scope1.docx`
- 範圍 2（封面）：開內建名樣式 Title(Ttl)（粗體 26pt）/Subtitle(Sbt)（20pt）；
  表格框線進自訂 table style FooterTable/SignatureTable（footer1 追溯改走）；
  標題頁 10pt 段落標記怪癖保留直接 markRPr → `cd261127a9_scope2.docx`
- 範圍 3（內文）：簇重算＝97（effective 級真值；段級家族 21 種）→ 審表
  D1–D10 → `cd261127a9_scope3.docx`：1180 段重映射（CellCenter 725／
  ItemLabel 122／ItemValue 110／Normal 165）、1695 run rPr 縮減（kern=0 全
  保留＝文件級別關 kerning）、Normal 加 Calibri latin＋szCs12、H1/H2 style
  行距定義修正到實際值

### 範圍 3 三大坑（bisect 定位，A/B 實測）
1. **markRPr 盲區**：標題段隱藏直接 markRPr（H1 mark＝16pt 非粗 Calibri
   override 掉 style 的 Cambria 26pt）——build 前 dump 段實際 XML、不碰既有
   markRPr；semantics.py 已補 rFonts theme 屬性（asciiTheme/eastAsiaTheme，
   漏讀會讓 Cambria 在簇簽名裡隱形）
2. **LO spacing 繼承怪癖**：style 繼承 line=240 ≠ 段級直接 line=240
   （7 頁 reflow）——標題段直接 spacing 保留；style 定義改 240 本身安全
3. **EA 字體機器依賴**：theme minor ea=空 → 無显式 eastAsia 的 run 靠機器
   CJK 預設（不同機器字體不同）——Normal 只釘 ascii/hAnsi Calibri，
   **禁**把 eastAsia 釘進 Normal（會改這些 run 的 effective CJK 字體）

另：semantics.py 修過「裸 `<w:b/>`（粗體 ON）誤讀成 absent」——跑簇一律用修後版。

### 第 5 步拆 part（2026-12-01，split/merge PASS）
- 5 個 part（章節＝AI 產出原子單位）：cover / ch1 / hba / raid / hdd
- part = 自包含 mini-docx：完整 zip 複製、只換 word/document.xml（body slice＋
  synthesized body sectPr）；本文件 body slice 不使用 r:id → merge 零 rels 重映射
- 三門：merge 重建 document.xml **sha256 位元組級＝原版**、LO 25/25 零像素差、
  Word 2010 20 頁＋逐頁相同
- 坑：scratch venv 會被 24h 清空（venv 建持久位置）；GitHub API repo 根
  endpoint 帶 trailing slash 時 fine-grained token 回 404

## 檔案
- `parser.py` / `generate.py` / `compare.py` / `render_compare.py`：
  第 3 步 round-trip 管線（IR 解析／重組／XML 比對／渲染比對）
- `build_skeleton.py` / `verify_skeleton.py`：A9 骨架版
- `semantics.py`：pPr/rPr → 語義欄位（裸 `<w:b/>`=ON、rFonts theme 屬性）
- `scope1_hf.py` / `scope2_cover.py`：頁首頁尾／封面解剖
- `build_scope2.py` / `build_scope3.py`：範圍 2/3 建置（樣式層＋段落重映射＋run 瘦身）
- `scope3_clusters.py` / `scope3_families.py` / `scope3_family_detail.py`：
  簇重算（完整 effective 解算）與 21 家族 run 層明細
- `parts.py`：第 5 步 split/merge（`parts.py split SRC [OUT]`、
  `parts.py merge PARTSDIR [OUT]`）＋邊界安全 assert（bookmark/fldChar 不跨 part）

## 目標檔結構重點（2026 DVT 相容性報告版式）
- 2 sections：封面（titlePg、信紙 first-only）+ 內文（無頁首頁尾 → 依 OOXML
  繼承規則，內文全頁繼承 section 1 的 default footer＝有框線表格頁尾）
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
- 見上方「範圍 3 三大坑」（markRPr 盲區／LO spacing 繼承／EA 字體）

## 下一步
1. ~~正常化~~ 完成（範圍 1+2+3，2026-11-29）
2. ~~拆 part（章節表為界）+ merge~~ 完成（2026-12-01，三門 PASS，含位元組級
   重建驗證）
3. part 資料欄位 schema（data/layout 分離——AI 填資料＋挑 layout 產出 part）
4. 正式 PDF = Word 2010 管線轉驗證通過 docx 的產物（LO 只當 A/B 驗證引擎）

> 實驗原始檔（內部報告 docx）不放此 repo。
