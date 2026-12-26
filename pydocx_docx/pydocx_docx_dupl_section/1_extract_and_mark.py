import json
import docx


def process_paragraph_runs(p, prefix: str, mapping: dict, update_xml: bool = True):
    """透過 OpenXML (w:r) 遍歷段落內所有的 <w:r> 與 <w:t>，確保不漏掉超連結等特殊結構。"""
    # 1. 抓取段落下「所有」<w:r> 執行區塊 (包含超連結 w:hyperlink 裡的 w:r)
    r_elements = p._p.xpath(".//w:r")

    for r_idx, r_elem in enumerate(r_elements):
        # 2. 抓取該 <w:r> 底下的 <w:t>
        t_elements = r_elem.xpath("./w:t")
        for t_idx, t_elem in enumerate(t_elements):
            key = f"{prefix}_r{r_idx}_t{t_idx}"
            original_text = t_elem.text or ""

            mapping[key] = original_text

            if update_xml:
                t_elem.text = f"{{{{{key}}}}}"

    # 3. 補網機制：針對極少數沒有被包裹在 <w:r> 裡面的孤立 <w:t>
    orphan_t = p._p.xpath(".//w:t[not(ancestor::w:r)]")
    for orphan_idx, t_elem in enumerate(orphan_t):
        key = f"{prefix}_orphan_t{orphan_idx}"
        original_text = t_elem.text or ""
        mapping[key] = original_text
        if update_xml:
            t_elem.text = f"{{{{{key}}}}}"


def extract_and_mark(input_docx: str, output_docx: str, output_json: str):
    """階段 1：將原始 Word 轉換為 [包含 p_r_t 座標的 Word] 與 [對照 JSON]"""
    doc = docx.Document(input_docx)
    mapping = {}

    # 1.1 處理主內文段落
    for p_idx, p in enumerate(doc.paragraphs):
        process_paragraph_runs(p, f"doc_p{p_idx}", mapping)

    # 1.2 處理主內文表格
    for tbl_idx, table in enumerate(doc.tables):
        for row_idx, row in enumerate(table.rows):
            for col_idx, cell in enumerate(row.cells):
                for p_idx, p in enumerate(cell.paragraphs):
                    prefix = f"tbl{tbl_idx}_r{row_idx}_c{col_idx}_p{p_idx}"
                    process_paragraph_runs(p, prefix, mapping)

    # 1.3 處理頁首與頁尾
    for s_idx, section in enumerate(doc.sections):
        header = section.header
        if header and not header.is_linked_to_previous:
            for p_idx, p in enumerate(header.paragraphs):
                process_paragraph_runs(p, f"sec{s_idx}_hdr_p{p_idx}", mapping)

        footer = section.footer
        if footer and not footer.is_linked_to_previous:
            for p_idx, p in enumerate(footer.paragraphs):
                process_paragraph_runs(p, f"sec{s_idx}_ftr_p{p_idx}", mapping)

    # 儲存座標 Word 檔
    doc.save(output_docx)

    # 匯出 JSON 對照表
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)

    print("【階段 1 完成】")
    print(f"  └─ 座標 Word 檔：{output_docx}")
    print(
        f"  └─ 對照 JSON 檔：{output_json} (共提取 {len(mapping)} 個精準座標)"
    )


if __name__ == "__main__":
    extract_and_mark(
        input_docx="Template.docx",
        output_docx="Template_Marked.docx",
        output_json="mapping.json",
    )