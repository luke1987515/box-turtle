import json
import docx


def replace_in_paragraph(p, placeholder_map: dict):
    """直接從段落 XML 節點搜尋並替換 <w:t>，確保 100% 涵蓋所有文字區塊"""
    t_elements = p._p.xpath(".//w:t")
    for t_elem in t_elements:
        current_text = t_elem.text
        if current_text in placeholder_map:
            t_elem.text = placeholder_map[current_text]


def render_docx(marked_docx: str, json_path: str, output_final_docx: str):
    """階段 2：根據 [座標 Word] 與 [對照 JSON] 寫回內容並套印出最終 Word"""
    doc = docx.Document(marked_docx)

    # 讀取對照表 JSON
    with open(json_path, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    # 將 Key 轉為標準的 {{KEY}} 佔位符格式對照字典
    placeholder_map = {f"{{{{{k}}}}}": str(v) for k, v in mapping.items()}

    # 2.1 替換主內文段落
    for p in doc.paragraphs:
        replace_in_paragraph(p, placeholder_map)

    # 2.2 替換主內文表格
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_paragraph(p, placeholder_map)

    # 2.3 替換頁首與頁尾
    for section in doc.sections:
        if section.header and not section.header.is_linked_to_previous:
            for p in section.header.paragraphs:
                replace_in_paragraph(p, placeholder_map)

        if section.footer and not section.footer.is_linked_to_previous:
            for p in section.footer.paragraphs:
                replace_in_paragraph(p, placeholder_map)

    # 儲存最終結果檔
    doc.save(output_final_docx)

    print("【階段 2 完成】")
    print(f"  └─ 成功套印至最終檔案：{output_final_docx}")


if __name__ == "__main__":
    render_docx(
        marked_docx="Template_Marked.docx",
        json_path="mapping.json",
        output_final_docx="Final_Output.docx",
    )