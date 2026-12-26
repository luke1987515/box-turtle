import csv
import json
import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from docx import Document
import win32com.client  # 專門用於處理 (Windows + Word) .doc 背景轉檔

def ensure_docx_format(file_path):
    """
    (Windows + Word 專用)
    檢查檔案是否為 .doc，如果是則透過背景 Word (COM) 轉換為 .docx 並傳回新路徑。
    若原本就是 .docx 則直接傳回原路徑。
    """
    if not os.path.exists(file_path):
        return file_path

    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".doc":
        docx_path = os.path.splitext(file_path)[0] + ".docx"
        
        # 啟動隱藏的 Word 應用程式背景轉檔
        try:
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            word.DisplayAlerts = False  # 關閉視窗提示彈窗

            abs_doc_path = os.path.abspath(file_path)
            abs_docx_path = os.path.abspath(docx_path)

            doc = word.Documents.Open(abs_doc_path)
            # FileFormat=16 代表相容性最高的 docx 格式
            doc.SaveAs2(abs_docx_path, FileFormat=16)
            doc.Close()
            word.Quit()

            return docx_path

        except Exception as e:
            raise RuntimeError(f"透過 Microsoft Word 轉換 .doc 檔案失敗：{e}")

    return file_path


class IntegratedReportApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Word 報告自動生成系統 v2.2 - (Windows+Word .doc 自動轉檔版)")
        self.root.geometry("750x700")
        self.root.minsize(650, 550)

        # 全域共享變數
        default_tpl = "Template.docx" if os.path.exists("Template.docx") else ("Template.doc" if os.path.exists("Template.doc") else "")
        self.template_docx_path = tk.StringVar(value=default_tpl)
        self.csv_file_path = tk.StringVar()
        self.preview_filename = tk.StringVar(value="尚未載入檔名...")
        
        # 套印相關容器
        self.tag_vars = {}        # { Tag: tk.StringVar }
        self.address_map = {}      # { Address: Tag }
        self.raw_csv_rows = []

        # 建立 Notebook 雙分頁
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)

        self.tab1 = ttk.Frame(self.notebook)
        self.tab2 = ttk.Frame(self.notebook)

        self.notebook.add(self.tab1, text=" 🔍 1. 封面標籤掃描器 ")
        self.notebook.add(self.tab2, text=" 📝 2. 報告編輯與產出 ")

        # 建構分頁 UI
        self._build_tab1()
        self._build_tab2()

    # ==========================================
    # Tab 1: 標籤掃描器邏輯 (支援 .doc/.docx + 自動標籤比對)
    # ==========================================
    def _build_tab1(self):
        # 1. 範本選擇區
        frame_top = ttk.LabelFrame(self.tab1, text=" 範本設定 ", padding=10)
        frame_top.pack(fill="x", padx=15, pady=10)

        ttk.Label(frame_top, text="Word 範本檔:").grid(row=0, column=0, sticky="w", padx=5)
        ttk.Entry(frame_top, textvariable=self.template_docx_path, width=45).grid(row=0, column=1, padx=5, sticky="ew")
        ttk.Button(frame_top, text="瀏覽...", command=self._browse_template).grid(row=0, column=2, padx=5)
        ttk.Button(frame_top, text="🔍 開始掃描封面", command=self._scan_cover_nodes).grid(row=0, column=3, padx=5)
        frame_top.columnconfigure(1, weight=1)

        # 2. 視覺化表格清單 (Treeview)
        frame_tree = ttk.LabelFrame(self.tab1, text=" 封面文字座標清單 (雙擊列可編輯 Tag) ", padding=10)
        frame_tree.pack(fill="both", expand=True, padx=15, pady=5)

        columns = ("Address", "Original_Text", "Tag")
        self.tree = ttk.Treeview(frame_tree, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("Address", text="座標 ID (Address)")
        self.tree.heading("Original_Text", text="原本內容 (Original Content)")
        self.tree.heading("Tag", text="綁定標籤 (Tag Name)")

        self.tree.column("Address", width=180, anchor="w")
        self.tree.column("Original_Text", width=280, anchor="w")
        self.tree.column("Tag", width=200, anchor="w")

        scrollbar = ttk.Scrollbar(frame_tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 雙擊事件綁定
        self.tree.bind("<Double-1>", self._on_tree_double_click)

        # 3. 底部動作區
        frame_bottom = ttk.Frame(self.tab1, padding=10)
        frame_bottom.pack(fill="x", padx=15)

        ttk.Label(frame_bottom, text="💡 提示：支援 .doc/.docx，雙擊表格內容可自訂語意標籤。", foreground="#555").pack(side="left")
        ttk.Button(frame_bottom, text="💾 產生對照檔 (JSON/CSV) 並切換至分頁 2", command=self._export_mapping_and_switch).pack(side="right")

    def _browse_template(self):
        filename = filedialog.askopenfilename(
            title="選擇 Word 範本",
            filetypes=[("Word 檔案", "*.docx;*.doc"), ("所有檔案", "*.*")]
        )
        if filename:
            self.template_docx_path.set(filename)

    def _is_section_or_page_break(self, paragraph):
        pPr = paragraph._p.pPr
        if pPr is not None and pPr.sectPr is not None:
            return True
        for run in paragraph.runs:
            if 'lastRenderedPageBreak' in run._r.xml or 'w:br' in run._r.xml:
                return True
        return False

    def _scan_cover_nodes(self):
        raw_path = self.template_docx_path.get()
        if not os.path.exists(raw_path):
            messagebox.showerror("錯誤", f"找不到 Word 範本：{raw_path}")
            return

        # 🎯 遇 .doc 格式自動經由 MS Word 轉存為 .docx
        try:
            path = ensure_docx_format(raw_path)
            self.template_docx_path.set(path)  # 自動升級 GUI 上的檔案路徑為 .docx
        except Exception as e:
            messagebox.showerror("轉檔失敗", f"無法將 .doc 轉換為 .docx，請確定已安裝 Word。\n\n詳細原因：{str(e)}")
            return

        # 清空 Treeview
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 🎯 自動比對規則庫
        auto_tag_rules = {
            "{Report_Title}": "Report_Title",
            "{Model_Name}": "Model_Name",
            "{Part_Number}": "Part_Number",
            "{Doc_Number}": "Doc_Number",
            "{Doc_Version}": "Doc_Version",
            "Doc. Number": "Doc_Number",
            "Doc. Version": "Doc_Version"
        }

        def get_auto_tag(text):
            text_clean = text.strip()
            if text_clean in auto_tag_rules:
                return auto_tag_rules[text_clean]
            for rule_key, tag_value in auto_tag_rules.items():
                if rule_key in text_clean:
                    return tag_value
            return ""

        try:
            doc = Document(path)
            count = 0
            auto_tagged_count = 0

            # 1. 走訪段落 (遇分節/分頁停止)
            for p_idx, paragraph in enumerate(doc.paragraphs):
                if self._is_section_or_page_break(paragraph):
                    break
                for r_idx, run in enumerate(paragraph.runs):
                    text = run.text.strip()
                    if text:
                        coord_id = f"doc_p{p_idx}_r{r_idx}_t0"
                        auto_tag = get_auto_tag(text)
                        if auto_tag:
                            auto_tagged_count += 1
                        self.tree.insert("", "end", values=(coord_id, text, auto_tag))
                        count += 1

            # 2. 走訪表格
            for t_idx, table in enumerate(doc.tables):
                for r_idx, row in enumerate(table.rows):
                    for c_idx, cell in enumerate(row.cells):
                        for p_idx, paragraph in enumerate(cell.paragraphs):
                            for run_idx, run in enumerate(paragraph.runs):
                                text = run.text.strip()
                                if text:
                                    coord_id = f"tbl{t_idx}_r{r_idx}_c{c_idx}_p{p_idx}_run{run_idx}"
                                    auto_tag = get_auto_tag(text)
                                    if auto_tag:
                                        auto_tagged_count += 1
                                    self.tree.insert("", "end", values=(coord_id, text, auto_tag))
                                    count += 1

            messagebox.showinfo(
                "掃描完成", 
                f"已為封面找到 {count} 個文字節點！\n"
                f"✨ 自動辨識帶入：{auto_tagged_count} 個關鍵標籤。\n\n"
                f"其餘未帶入欄位亦可雙擊 Tag 欄位手動補充。"
            )

        except Exception as e:
            messagebox.showerror("掃描失敗", str(e))

    def _on_tree_double_click(self, event):
        item_id = self.tree.selection()
        if not item_id:
            return
        
        item = item_id[0]
        current_values = self.tree.item(item, "values")
        coord_id, orig_text, current_tag = current_values

        new_tag = simpledialog.askstring(
            "設定標籤名稱", 
            f"位置: {coord_id}\n內容: \"{orig_text}\"\n\n請輸入標籤名稱 (例如 Report_Title):",
            initialvalue=current_tag
        )

        if new_tag is not None:
            self.tree.item(item, values=(coord_id, orig_text, new_tag.strip()))

    def _export_mapping_and_switch(self):
        items = self.tree.get_children()
        if not items:
            messagebox.showwarning("警告", "請先進行封面掃描！")
            return

        mapping_result = {}
        csv_rows = []

        for item in items:
            coord_id, orig_text, tag = self.tree.item(item, "values")
            if tag:
                mapping_result[coord_id] = tag
                csv_rows.append({
                    "Address": coord_id,
                    "Tag": tag,
                    "Original_Content": orig_text,
                    "New_Content": orig_text
                })

        if not csv_rows:
            messagebox.showwarning("警告", "您尚未為任何文字節點設定 Tag！")
            return

        json_path = "cover_mapping.json"
        csv_path = "cover_data.csv"

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(mapping_result, f, ensure_ascii=False, indent=4)

        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
            fieldnames = ["Address", "Tag", "Original_Content", "New_Content"]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_rows)

        messagebox.showinfo("成功", f"對照檔已成功匯出！\nJSON: {json_path}\nCSV: {csv_path}\n\n系統將自動幫您切換至編輯頁面。")

        # 自動切換到 Tab 2 並自動載入生成的 CSV
        self.csv_file_path.set(os.path.abspath(csv_path))
        self._load_and_build_form(csv_path)
        self.btn_run.config(state="normal")
        self.notebook.select(self.tab2)

    # ==========================================
    # Tab 2: 報告編輯與產出邏輯
    # ==========================================
    def _build_tab2(self):
        # 1. 檔案選取區
        file_frame = ttk.LabelFrame(self.tab2, text=" 1. 檔案設定 ", padding=10)
        file_frame.pack(fill="x", padx=15, pady=5)

        ttk.Label(file_frame, text="CSV 資料檔:").grid(row=0, column=0, sticky="w", padx=5)
        path_entry = ttk.Entry(file_frame, textvariable=self.csv_file_path, width=40)
        path_entry.grid(row=0, column=1, padx=5, sticky="ew")

        btn_browse = ttk.Button(file_frame, text="瀏覽...", command=self._browse_csv)
        btn_browse.grid(row=0, column=2, padx=5)
        file_frame.columnconfigure(1, weight=1)

        # 2. 封面標籤編輯區 (含捲軸)
        form_frame = ttk.LabelFrame(self.tab2, text=" 2. 封面標籤內容編輯 ", padding=10)
        form_frame.pack(fill="both", expand=True, padx=15, pady=5)

        self.canvas = tk.Canvas(form_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(form_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 3. 預覽檔名顯示區
        preview_frame = ttk.LabelFrame(self.tab2, text=" 3. 預覽產出檔名 ", padding=10)
        preview_frame.pack(fill="x", padx=15, pady=5)

        lbl_preview = ttk.Label(
            preview_frame, 
            textvariable=self.preview_filename, 
            font=("Consolas", 10, "bold"), 
            foreground="#1D6F42"
        )
        lbl_preview.pack(anchor="w", padx=5)

        # 4. 執行日誌區
        log_frame = ttk.LabelFrame(self.tab2, text=" 4. 執行日誌 ", padding=5)
        log_frame.pack(fill="x", padx=15, pady=5)

        self.log_text = tk.Text(log_frame, state="disabled", wrap="word", height=4)
        self.log_text.pack(fill="both", expand=True)

        # 5. 底部按鈕區
        bottom_frame = ttk.Frame(self.tab2, padding=5)
        bottom_frame.pack(fill="x", padx=15, pady=5)

        self.btn_run = ttk.Button(bottom_frame, text="🚀 產生 Word 報告", command=self._generate_report, state="disabled")
        self.btn_run.pack(side="right", padx=5)

        self.log_message("系統初始化完成。請至 Tab 1 按下「開始掃描封面」產生最新對照資料。")

    def log_message(self, message):
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"> {message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _browse_csv(self):
        filename = filedialog.askopenfilename(
            title="選擇 cover_data.csv",
            filetypes=[("CSV 檔案", "*.csv"), ("所有檔案", "*.*")]
        )
        if filename:
            self.csv_file_path.set(filename)
            self.log_message(f"已載入檔案: {filename}")
            self._load_and_build_form(filename)
            self.btn_run.config(state="normal")

    def _load_and_build_form(self, csv_path):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        self.tag_vars.clear()
        self.address_map.clear()
        self.raw_csv_rows.clear()

        encodings = ['utf-8-sig', 'cp950', 'utf-8', 'big5']
        loaded = False
        for enc in encodings:
            try:
                with open(csv_path, mode='r', encoding=enc) as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        self.raw_csv_rows.append(row)
                loaded = True
                break
            except (UnicodeDecodeError, UnicodeError):
                continue

        if not loaded:
            self.log_message("❌ 無法讀取 CSV 檔案，請檢查編碼格式！")
            return

        row_idx = 0
        for row in self.raw_csv_rows:
            address = row.get("Address", "").strip()
            tag = row.get("Tag", "").strip()
            new_val = row.get("New_Content", "")
            orig_val = row.get("Original_Content", "")
            val = new_val if (new_val is not None and new_val != "") else orig_val

            if address and tag:
                self.address_map[address] = tag
                if tag not in self.tag_vars:
                    var = tk.StringVar(value=val)
                    var.trace_add("write", lambda *args: self._update_filename_preview())
                    self.tag_vars[tag] = var

                    ttk.Label(self.scrollable_frame, text=f"{tag}:", font=("Microsoft JhengHei", 9, "bold")).grid(
                        row=row_idx, column=0, sticky="w", padx=10, pady=4
                    )
                    entry = ttk.Entry(self.scrollable_frame, textvariable=var, width=45)
                    entry.grid(row=row_idx, column=1, sticky="ew", padx=10, pady=4)
                    
                    row_idx += 1

        self.scrollable_frame.columnconfigure(1, weight=1)
        self.log_message(f"成功加載 {len(self.tag_vars)} 個可編輯標籤欄位。")
        self._update_filename_preview()

    def _update_filename_preview(self):
        tag_data = {tag: var.get().strip() for tag, var in self.tag_vars.items()}

        doc_number = tag_data.get("Doc_Number", "")
        part_number = tag_data.get("Part_Number", "")
        model_name = tag_data.get("Model_Name", "")
        report_title = tag_data.get("Report_Title", "")
        doc_version = tag_data.get("Doc_Version", "")

        if not (doc_number and part_number and model_name and report_title and doc_version):
            self.preview_filename.set("⚠️ 缺少關鍵標籤，無法生成動態檔名")
            return

        part_code_map = {'P': 'PSG', 'E': 'ESG', 'J': 'SSG'}
        second_char = part_number[1].upper() if len(part_number) >= 2 else ""
        parsed_part = part_code_map.get(second_char, "UNKNOWN_PART")

        title_map = {
            "Engineering Validation Test Report": "EVT",
            "Design Validation Test Report": "DVT",
            "Engineer Change Test Report": "EC"
        }
        clean_title = re.sub(r'\s+', ' ', report_title).strip()
        parsed_title = title_map.get(clean_title, "REPORT")

        raw_filename = f"{doc_number}-{parsed_part}_{model_name}_{parsed_title} Test Report Ver {doc_version}.docx"
        safe_filename = re.sub(r'[\\/:*?"<>|]', '_', raw_filename)

        self.preview_filename.set(safe_filename)

    def _generate_report(self):
        output_filename = self.preview_filename.get()
        if "⚠️" in output_filename or "尚未" in output_filename:
            messagebox.showwarning("警告", "請確保標籤資料完整再進行生成！")
            return

        template_path = self.template_docx_path.get()
        if not os.path.exists(template_path):
            messagebox.showerror("錯誤", f"找不到 Word 範本檔 ({template_path})！")
            return

        self.log_message(f"開始執行報告生成作業...")

        address_to_val = {}
        for addr, tag in self.address_map.items():
            if tag in self.tag_vars:
                address_to_val[addr] = self.tag_vars[tag].get()

        try:
            doc = Document(template_path)

            for p_idx, paragraph in enumerate(doc.paragraphs):
                for r_idx, run in enumerate(paragraph.runs):
                    coord_id = f"doc_p{p_idx}_r{r_idx}_t0"
                    if coord_id in address_to_val:
                        run.text = address_to_val[coord_id]

            for t_idx, table in enumerate(doc.tables):
                for r_idx, row in enumerate(table.rows):
                    for c_idx, cell in enumerate(row.cells):
                        for p_idx, paragraph in enumerate(cell.paragraphs):
                            for run_idx, run in enumerate(paragraph.runs):
                                coord_id = f"tbl{t_idx}_r{r_idx}_c{c_idx}_p{p_idx}_run{run_idx}"
                                if coord_id in address_to_val:
                                    run.text = address_to_val[coord_id]

            doc.save(output_filename)
            self.log_message(f"🎉 成功生成 Word 報告：{output_filename}")
            messagebox.showinfo("成功", f"報告已成功匯出至：\n{output_filename}")

        except PermissionError:
            self.log_message(f"❌ 存檔失敗：檔案 {output_filename} 正被 Word 使用中。")
            messagebox.showerror("檔案被存取中", f"無法寫入 {output_filename}！\n請先關閉該 Word 檔再試一次。")
        except Exception as e:
            self.log_message(f"❌ 發生未知錯誤: {str(e)}")
            messagebox.showerror("錯誤", f"生成報告時發生錯誤：\n{str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = IntegratedReportApp(root)
    root.mainloop()