import copy
from docx import Document
from docx.text.paragraph import Paragraph

def duplicate_section_in_doc(doc_path, target_heading_text, output_path, new_heading_suffix=" - 副本"):
    # 讀取你的 Template.docx
    doc = Document(doc_path)
    
    # 取得 body 內的所有子元素（包含段落與表格）
    body_elements = list(doc.element.body)
    
    start_index = None
    end_index = None
    target_level = None
    
    # 1. 尋找目標章節起點
    for i, element in enumerate(body_elements):
        if element.tag.endswith('p'):
            p = Paragraph(element, doc)
            if p.text.strip() == target_heading_text:
                start_index = i
                target_level = p.style.name if p.style else None
                break
                
    if start_index is None:
        print(f"❌ 錯誤：在 {doc_path} 中找不到標題為 '{target_heading_text}' 的章節。")
        return

    # 2. 尋找目標章節終點（下一個同階級標題，或文件末端）
    for i in range(start_index + 1, len(body_elements)):
        element = body_elements[i]
        if element.tag.endswith('p'):
            p = Paragraph(element, doc)
            if p.style and p.style.name == target_level and p.text.strip():
                end_index = i
                break
                
    if end_index is None:
        end_index = len(body_elements)

    # 3. 深拷貝目標區間的所有 XML 元素
    elements_to_duplicate = body_elements[start_index:end_index]
    insertion_anchor = body_elements[end_index] if end_index < len(body_elements) else None
    
    # 4. 複製並插入 XML 元素
    for orig_elem in elements_to_duplicate:
        copied_elem = copy.deepcopy(orig_elem)
        
        # 自動為複製出來的章節新標題加上後綴（避免檔內有兩個完全同名的標題）
        if orig_elem is elements_to_duplicate[0] and copied_elem.tag.endswith('p'):
            copied_p = Paragraph(copied_elem, doc)
            if new_heading_suffix:
                copied_p.text = copied_p.text + new_heading_suffix
        
        # 插入至指定位置
        if insertion_anchor is not None:
            insertion_anchor.addprevious(copied_elem)
        else:
            doc.element.body.append(copied_elem)

    # 5. 儲存成新檔案（或覆蓋原檔）
    doc.save(output_path)
    print(f"✨ 成功！已將 '{target_heading_text}' 複製並插入，結果已儲存至：{output_path}")

# ================= 實際呼叫範例 =================
if __name__ == "__main__":
    # 1. 輸入檔案：你的 Template.docx
    input_file = "Template.docx"
    
    # 2. 你想要複製的章節標題文字（請精準匹配檔內的標題名稱）
    heading_to_copy = "Summary"  # <-- 請修改為你 Template.docx 中的實際標題名稱
    
    # 3. 輸出檔案名稱（可以另存新檔，或是填 "Template.docx" 直接覆蓋原檔）
    output_file = "Template_updated.docx"
    
    # 執行複製
    duplicate_section_in_doc(
        doc_path=input_file,
        target_heading_text=heading_to_copy,
        output_path=output_file,
        new_heading_suffix=" (副本)"  # 若不需要後綴，可設為 ""
    )