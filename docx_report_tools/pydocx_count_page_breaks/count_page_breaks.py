import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def count_page_breaks(doc_path):
    doc = docx.Document(doc_path)
    
    manual_breaks = 0
    page_break_befores = 0
    
    for p in doc.paragraphs:
        # 1. 檢查段落屬性是否有設定 "Page Break Before"
        if p.paragraph_format.page_break_before:
            page_break_befores += 1
            
        # 2. 檢查 Run 裡面是否有插入 "Manual Page Break" XML 標籤 (<w:br w:type="page"/>)
        for run in p.runs:
            # 尋找 <w:br> 標籤
            brs = run._r.findall(qn('w:br'))
            for br in brs:
                # 判斷 br 的 type 是否為 page（或是預設無 type 的分頁）
                br_type = br.get(qn('w:type'))
                if br_type == 'page':
                    manual_breaks += 1

    total = manual_breaks + page_break_befores
    
    print(f"手動分頁符號 (Ctrl+Enter): {manual_breaks} 個")
    print(f"段落「前頁分頁」設定: {page_break_befores} 個")
    print(f"總計分頁符號: {total} 個")
    
    return total

# 使用範例
# count_page_breaks("your_document.docx")
count_page_breaks("Template.docx")