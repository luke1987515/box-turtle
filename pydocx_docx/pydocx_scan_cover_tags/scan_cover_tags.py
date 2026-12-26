import csv
import json
import os
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.ns import qn

def is_cover_end(paragraph):
    """
    精準判斷該段落是否為封面的終點（包含分節符號、手動分頁符號、前頁分頁）
    """
    pPr = paragraph._p.pPr

    if pPr is not None:
        # 1. 檢查是否包含分節符號 (Section Break)
        if pPr.sectPr is not None:
            return True
        
        # 2. 檢查段落格式是否有勾選「前頁分頁 (Page Break Before)」
        if pPr.find(qn('w:pageBreakBefore')) is not None:
            return True

    # 3. 檢查 Run 裡面是否有手動分頁符號 (Ctrl + Enter -> <w:br w:type="page"/>)
    for run in paragraph.runs:
        brs = run._r.findall(qn('w:br'))
        for br in brs:
            br_type = br.get(qn('w:type'))
            if br_type is None or br_type == 'page':
                return True

    return False

def generate_cover_nodes(doc):
    """
    按自然出現順序遍歷 doc.element.body 的所有子元素（段落與表格共用同一迴圈）
    遇到第一個分頁/分節符號時聯動中止所有掃描
    """
    p_idx = 0
    t_idx = 0

    # 使用 doc.element.body 正確存取 DOM 子節點
    for child in doc.element.body:
        tag = child.tag

        # Case 1: 處理段落元素 (<w:p>)
        if tag.endswith('p'):
            paragraph = Paragraph(child, doc)

            # 判斷是否遇到封面的終點 (分節符號、強制分頁、前頁分頁)
            if is_cover_end(paragraph):
                print(f"\n[提示] 於段落 index {p_idx} 偵測到分節/分頁符號，正式停止封面掃描（含後續表格）。")
                break

            for r_idx, run in enumerate(paragraph.runs):
                if run.text.strip():
                    coord_id = f"doc_p{p_idx}_r{r_idx}_t0"
                    yield coord_id, run.text

            p_idx += 1  # 僅針對實際段落累加 index

        # Case 2: 處理表格元素 (<w:tbl>)
        elif tag.endswith('tbl'):
            table = Table(child, doc)
            visited_cells = set()  # 💡 用來紀錄已經處理過的 cell XML 物件 (_tc)

            for r_idx, row in enumerate(table.rows):
                for c_idx, cell in enumerate(row.cells):
                    
                    # 💡 若這個儲存格是因為「欄/列合併」而被重複讀取，則自動跳過
                    if cell._tc in visited_cells:
                        continue
                    visited_cells.add(cell._tc)

                    for cell_p_idx, cell_paragraph in enumerate(cell.paragraphs):
                        for run_idx, run in enumerate(cell_paragraph.runs):
                            if run.text.strip():
                                coord_id = f"tbl{t_idx}_r{r_idx}_c{c_idx}_p{cell_p_idx}_run{run_idx}"
                                yield coord_id, run.text

            t_idx += 1  # 僅針對實際表格累加 index

def interactive_tag_mapping(docx_path, output_json="cover_mapping.json", output_csv="cover_data.csv"):
    if not os.path.exists(docx_path):
        print(f"錯誤：找不到檔案 {docx_path}")
        return

    doc = Document(docx_path)
    mapping_result = {}
    csv_rows = []

    print("=" * 60)
    print(" 🚀 Word 封面標籤掃描工具（DOM 按順序整合掃描版）")
    print(" 按 Enter 跳過，輸入語意標籤 (例如 REPORT_TITLE) 進行綁定")
    print(" 輸入 'q' 可提前結束並存檔")
    print("=" * 60)

    for coord_id, original_text in generate_cover_nodes(doc):
        print(f"\n[定址座標]: {coord_id}")
        print(f"[原本內容]: \"{original_text}\"")
        
        user_input = input("請輸入標籤名稱 (Enter跳過 / q結束): ").strip()

        if user_input.lower() == 'q':
            print("\n已中斷掃描。")
            break
        elif user_input:
            semantic_tag = user_input
            
            mapping_result[coord_id] = semantic_tag
            
            csv_rows.append({
                "Address": coord_id,
                "Tag": semantic_tag,
                "Original_Content": original_text,
                "New_Content": original_text
            })
            
            print(f"  └─ 成功綁定: {coord_id} ➔ {semantic_tag}")

    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(mapping_result, f, ensure_ascii=False, indent=4)

    with open(output_csv, 'w', encoding='utf-8-sig', newline='') as f:
        fieldnames = ["Address", "Tag", "Original_Content", "New_Content"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    print("\n" + "=" * 60)
    print(f"✅ 設定完成！已同步產出：")
    print(f"  1. 標籤對照表: {output_json}")
    print(f"  2. 資料填寫檔: {output_csv}")
    print("=" * 60)

if __name__ == "__main__":
    interactive_tag_mapping("template_cover.docx")