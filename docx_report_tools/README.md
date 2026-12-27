# docx_report_tools

python-docx 報告工具 collection（2026-12-26 自獨立 repo `luke1987515/pydocx_docx` 整併搬入，來源說明見 `MIGRATED_FROM.md`）。

## 子工具（7 組）

- `gui_app/`：封面報告產生器——以 `Template.doc/docx`＋`cover_data.csv`＋`cover_mapping.json` 執行 `generate_cover_report.py`。
- `pydocx_extract_headings/`：標題萃取（`0_doc_to_docx.py` → `extract_headings.py`）。
- `pydocx_scan_cover_tags/`：封面標籤掃描（比對報告內 cover 欄位與模板）。
- `pydocx_docx_to_json/`：DOCX→JSON→再渲染回 DOCX 三段式（`0_doc_to_docx.py` → `1_extract_and_mark.py` → `2_render_from_json.py`）。
- `pydocx_docx_get_outline_level/`：取得檔案outline層級。
- `pydocx_count_page_breaks/`：統計分頁符數量。
- `pydocx_docx_dupl_section/`：重複節偵測。

## 使用

各子資料夾獨立可用；幾乎每組都附 `Template.doc` / `Template.docx` 模板。依賴 python-docx，部分工具需先以 `0_doc_to_docx.py` 把 .doc 轉 .docx。

> 2026-12-27 第九回合：移除實際客戶報告樣本（`RD/RE260326A11-PSG_SB204-SU DVT Test Report` 三份、`final_report_with_cover.docx`、含實際型號的 `cover_data.csv`——`pydocx_scan_cover_tags/` 已換成 `gui_app/` 的佔位符版）與一份佔位符命名的報告樣本。各 `Template.doc/docx` 因腳本以相對路徑引用且為功能模板而保留，**內文仍含型號識別字（SB202-SU／XP1-…），如需去識別化再另行處理**。git history 仍含已刪檔。

## 注意

- 子資料夾間的 Template/樣本檔為各自獨立攜帶（工具目錄會整體拷到現場機器使用），屬刻意設計，非冗餘。
- 報告產生類工具修改模板前先備份 `Template_mark.docx` 等已標記版本。