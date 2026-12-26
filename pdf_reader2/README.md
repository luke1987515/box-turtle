# pdf_reader2

在 PDF 全內文搜尋指定硬碟型號（Python，pdfplumber）。

## 檔案

- `pdf_reader2.py`：掃描腳本所在資料夾所有 .pdf，逐頁抽文字組組全檔案，檢查指定型號字串是否存在→輸出 `XXX in a file YYY.pdf` 或 `does NOT exist`。型號可經 argv 傳入（預設 `ST1200MM0018`）。
- `CD220415A0-XJ1-20246-12G Dual-BMC JBOD-DVT-A0.pdf`：規格書樣本（12G Dual-BMC JBOD DVT，13 頁）。

## 使用

```bash
pip install pdfplumber
python pdf_reader2.py                      # 預設型號
python pdf_reader2.py ST1200MM0018 ST1000NX0423   # 指定型號
```

## 注意

- PDF 需有文字層（掃描圖檔抽不出文字）。
- 用途：從規格書/BOM PDF 確認硬碟型號是否出現（相容性檢查輔助）。