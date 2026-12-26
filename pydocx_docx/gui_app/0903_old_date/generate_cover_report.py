import csv
import json
import os
import re
from docx import Document

def load_csv_data(csv_path):
    """
    讀取 4 欄式 CSV 資料檔（自動相容 UTF-8 / ANSI 編碼）：
    欄位: Address, Tag, Original_Content, New_Content
    傳回字典: 
        address_to_content: { "Address": "New_Content 或 Original_Content" }
        raw_rows: [ { "Address": ..., "Tag": ..., "New_Content": ... }, ... ]
    """
    address_to_content = {}
    raw_rows = []

    if not os.path.exists(csv_path):
        print(f"錯誤：找不到 CSV 檔案 {csv_path}")
        return address_to_content, raw_rows

    encodings_to_try = ['utf-8-sig', 'cp950', 'utf-8', 'big5', 'gbk']

    for enc in encodings_to_try:
        try:
            with open(csv_path, mode='r', encoding=enc) as f:
                reader = csv.DictReader(f)
                for row in reader:
                    raw_rows.append(row)
                    address = row.get("Address", "")
                    if address:
                        address = address.strip()
                        new_content = row.get("New_Content", "")
                        original_content = row.get("Original_Content", "")

                        # 若 New_Content 有內容則優先採用，若空值則退回 Original_Content
                        final_text = new_content if (new_content is not None and new_content != "") else original_content
                        address_to_content[address] = final_text
            break
        except (UnicodeDecodeError, UnicodeError):
            raw_rows = []
            continue

    return address_to_content, raw_rows

def build_dynamic_filename(raw_rows, default_output="final_report_with_cover.docx"):
    """
    根據 CSV 中的 Tag 與 New_Content，自動計算轉譯欄位並組裝成動態檔名：
    格式：$Doc_Number + "-" + $_Part_Number_ + "_" + $Model_Name + "_" + $_Report_Title_ + " Test Report Ver " + $Doc_Version + ".docx"
    """
    # 1. 建立 Tag 映射表
    tag_data = {}
    for row in raw_rows:
        tag = row.get("Tag", "").strip()
        new_val = row.get("New_Content", "").strip()
        orig_val = row.get("Original_Content", "").strip()
        final_val = new_val if new_val != "" else orig_val
        
        if tag:
            tag_data[tag] = final_val

    # 2. 提取基礎變數
    doc_number = tag_data.get("Doc_Number", "")
    part_number = tag_data.get("Part_Number", "")
    model_name = tag_data.get("Model_Name", "")
    report_title = tag_data.get("Report_Title", "")
    doc_version = tag_data.get("Doc_Version", "")

    # 若關鍵標籤不足，退回預設檔名
    if not (doc_number and part_number and model_name and report_title and doc_version):
        print("⚠️ [提示] 缺少必要的動態檔名標籤，將採用預設檔名產出。")
        return default_output

    # 3. 轉譯邏輯 1：Part_Number 第二碼對照 (P -> PSG, E -> ESG, J -> SSG)
    part_code_map = {
        'P': 'PSG',
        'E': 'ESG',
        'J': 'SSG'
    }
    second_char = part_number[1].upper() if len(part_number) >= 2 else ""
    parsed_part = part_code_map.get(second_char, "UNKNOWN_PART")

    # 4. 轉譯邏輯 2：Report_Title 簡寫對照
    title_map = {
        "Engineering Validation Test Report": "EVT",
        "Design Validation Test Report": "DVT",
        "Engineer Change Test Report": "EC"
    }
    clean_title = re.sub(r'\s+', ' ', report_title).strip()
    parsed_title = title_map.get(clean_title, "REPORT")

    # 5. 檔名組裝 (保持正確的單一空格)
    raw_filename = f"{doc_number}-{parsed_part}_{model_name}_{parsed_title} Test Report Ver {doc_version}.docx"

    # 6. 防呆保護：清除/替換 Windows 檔名非法字元 (\ / : * ? " < > |)
    safe_filename = re.sub(r'[\\/:*?"<>|]', '_', raw_filename)

    return safe_filename

def apply_cover_data(template_path, mapping_path, csv_path, output_path=None):
    if not os.path.exists(template_path):
        print(f"錯誤：找不到範本檔案 {template_path}")
        return
    if not os.path.exists(mapping_path):
        print(f"錯誤：找不到 Mapping JSON 檔案 {mapping_path}")
        return

    # 1. 載入 CSV 資料與 Mapping 表
    csv_data, raw_rows = load_csv_data(csv_path)  # { "doc_p0_r0_t0": "新內容" }
    
    with open(mapping_path, 'r', encoding='utf-8') as f:
        mapping = json.load(f)  # { "doc_p0_r0_t0": "COMPANY_NAME" }

    # 2. 自動計算動態產出檔名 (若未指定 output_path)
    if not output_path:
        output_path = build_dynamic_filename(raw_rows)

    doc = Document(template_path)

    # 3. 走訪段落並替換（僅替換 Mapping 表中有定義且 CSV 有提供內容的座標）
    replaced_count = 0
    for p_idx, paragraph in enumerate(doc.paragraphs):
        for r_idx, run in enumerate(paragraph.runs):
            coord_id = f"doc_p{p_idx}_r{r_idx}_t0"
            if coord_id in mapping and coord_id in csv_data:
                run.text = csv_data[coord_id]
                replaced_count += 1

    # 4. 走訪表格並替換（含封面表格）
    for t_idx, table in enumerate(doc.tables):
        for r_idx, row in enumerate(table.rows):
            for c_idx, cell in enumerate(row.cells):
                for p_idx, paragraph in enumerate(cell.paragraphs):
                    for run_idx, run in enumerate(paragraph.runs):
                        coord_id = f"tbl{t_idx}_r{r_idx}_c{c_idx}_p{p_idx}_run{run_idx}"
                        if coord_id in mapping and coord_id in csv_data:
                            run.text = csv_data[coord_id]
                            replaced_count += 1

    # 5. 存檔 (包含 PermissionError 檔案佔用捕獲)
    try:
        doc.save(output_path)
        print("=" * 60)
        print(f"🎉 封面資料套用成功！")
        print(f"  └─ 共更新了 {replaced_count} 個定址節點")
        print(f"  └─ 產出檔案: {output_path}")
        print("=" * 60)
    except PermissionError:
        print("\n" + "❌" * 30)
        print(f"錯誤：無法寫入檔案 '{output_path}'！")
        print("原因：該檔案目前正被 Microsoft Word 或其他程式開啟中。")
        print("請先將該 Word 檔案關閉後，再重新執行一次腳本。")
        print("❌" * 30 + "\n")

if __name__ == "__main__":
    apply_cover_data(
        template_path="template_cover.docx",
        mapping_path="cover_mapping.json",
        csv_path="cover_data.csv"
        # 註：此處未傳入 output_path，程式將自動根據 CSV 內容動態生成檔名
    )