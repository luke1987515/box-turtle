import os
import win32com.client as win32

# 取得當前目錄下的 Template.doc 絕對路徑
current_dir = os.getcwd()
doc_path = os.path.join(current_dir, "Template.doc")
docx_path = os.path.join(current_dir, "Template.docx")

# 啟動背景 Word 應用程式
word = win32.gencache.EnsureDispatch("Word.Application")
word.Visible = False

try:
    print(f"正在開啟：{doc_path}")
    doc = word.Documents.Open(doc_path)

    # FileFormat=16 代表 Word Document (.docx) 格式
    doc.SaveAs2(docx_path, FileFormat=16)
    doc.Close()
    print(f"成功轉存為：{docx_path}")
finally:
    word.Quit()