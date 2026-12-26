import docx
from docx.oxml.ns import qn

def extract_headings(file_path):
    doc = docx.Document(file_path)
    headings = []

    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue

        level = None

        # 1. 優先從 python-docx 的樣式名稱判斷 (例如 "Heading 1", "Heading 2")
        if p.style and p.style.name.startswith('Heading '):
            try:
                level = int(p.style.name.split(' ')[1])
            except ValueError:
                pass

        # 2. 若 Style 不是 Heading，再檢查段落的獨立 XML (pPr -> outlineLvl)
        if level is None and p._p.pPr is not None:
            outline_lvl = p._p.pPr.find(qn('w:outlineLvl'))
            if outline_lvl is not None:
                level = int(outline_lvl.get(qn('w:val'))) + 1

        # 若有取得階層，則紀錄
        if level is not None:
            headings.append({
                'level': level,
                'title': text
            })

    return headings

# 執行驗證
results = extract_headings('Template.docx')
for h in results:
    indent = "  " * (h['level'] - 1)
    print(f"{indent}[階層 {h['level']}] {h['title']}")