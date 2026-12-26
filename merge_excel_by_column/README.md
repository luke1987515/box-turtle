# merge_excel_by_column

依指定欄位合併多份 Excel（Python，pandas）。

## 檔案

- `merge_excel_by_column.py`：掃描 `./xlsx_files/`（含子資料夾）所有 .xls/.xlsx→.xls 先經 xlrd 轉 .xlsx→全部讀入後依 `merge_column`（預設 `PartNumber`）合併→輸出 `merged.xlsx`。逐檔顯示處理進度與錯誤。

## 使用

1. 修改腳本頂部 `folder_path`（Excel 來源資料夾）、`output_file`、`merge_column`（合併鍵欄位名稱）。
2. 把 Excel 放進來源資料夾後執行：`python merge_excel_by_column.py`

## 依賴

pandas、openpyxl、xlrd（.xls 舊格式需要）。

## 注意

- 合併鍵欄位必須在所有來源檔都存在，否則該檔會跳過並報錯。
- 輸出檔若已存在會被覆蓋。