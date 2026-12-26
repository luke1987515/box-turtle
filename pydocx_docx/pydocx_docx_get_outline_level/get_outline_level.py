import docx
from docx.text.paragraph import Paragraph

def get_outline_level(p_element):
    """
    從段落 XML 中獲取大綱階層 (outlineLvl)。
    傳回值 0 代表 Level 1 (第一階章節), 1 代表 Level 2, 依此類推。
    若無設定則傳回 None。
    """
    pPr = p_element.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pPr')
    if pPr is not None:
        outlineLvl = pPr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}outlineLvl')
        if outlineLvl is not None:
            return int(outlineLvl.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val'))
    return None

def is_chapter_heading(p, target_level=1):
    """
    判斷段落是否為目標階層的章節標題。
    支援 1. 樣式名稱 (Heading 1 / 標題 1) 與 2. 底層大綱階層 (outlineLvl)。
    """
    # 方式 A: 透過樣式名稱判斷
    style_name = p.style.name.lower() if p.style else ""
    if f"heading {target_level}" in style_name or f"標題 {target_level}" in style_name:
        return True
    
    # 方式 B: 透過底層 OpenXML outlineLvl 判斷 (0 對應 Level 1)
    lvl = get_outline_level(p._p)
    if lvl is not None and lvl == (target_level - 1):
        return True
        
    return False

def analyze_chapter_elements(docx_path, chapter_level=1):
    """
    統計指定層級章節內的 Paragraph 與 Table 數量
    """
    doc = docx.Document(docx_path)
    
    chapters = []
    current_chapter = {
        'title': '前言 / 封面 / 標題前的內容',
        'paragraphs': 0,
        'tables': 0
    }
    
    # 遍歷 doc._element.body 的所有直接子元素
    for child in doc._element.body:
        tag = child.tag
        
        # 1. 處理段落元素 (<w:p>)
        if tag.endswith('p'):
            p = Paragraph(child, doc)
            
            # 檢查是否為新章節標題
            if is_chapter_heading(p, target_level=chapter_level):
                # 將上一章節的結果存入清單（若上一章沒有內容可視情況過濾）
                if current_chapter['paragraphs'] > 0 or current_chapter['tables'] > 0 or current_chapter['title'] != '前言 / 封面 / 標題前的內容':
                    chapters.append(current_chapter)
                
                # 開啟新章節
                current_chapter = {
                    'title': p.text.strip() or f"未命名章節 (Level {chapter_level})",
                    'paragraphs': 0, # 章節標題本身通常不計入內文段落，如需計入可設為 1
                    'tables': 0
                }
            else:
                # 普通段落（可根據需求過濾掉完全空白的段落）
                current_chapter['paragraphs'] += 1
                
        # 2. 處理表格元素 (<w:tbl>)
        elif tag.endswith('tbl'):
            current_chapter['tables'] += 1

    # 加入最後一個章節
    chapters.append(current_chapter)
    return chapters

# ================= 測試執行 =================
if __name__ == "__main__":
    file_path = "Template.docx"  # 請替換為你的 Word 檔案路徑
    
    # 統計 Level 1 (大標題/第一章) 的段落與表格數量
    results = analyze_chapter_elements(file_path, chapter_level=1)
    
    print(f"{'章節名稱':<35} | {'段落數量 (Paragraphs)':<20} | {'表格數量 (Tables)':<15}")
    print("-" * 75)
    for ch in results:
        print(f"{ch['title']:<35} | {ch['paragraphs']:<20} | {ch['tables']:<15}")