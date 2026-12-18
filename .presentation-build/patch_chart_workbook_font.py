import re
import sys
import zipfile
from pathlib import Path

path = Path(sys.argv[1])
font_name = sys.argv[2]
temporary = path.with_suffix(".patched.pptx")
with zipfile.ZipFile(path, "r") as source, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as target:
    for item in source.infolist():
        data = source.read(item.filename)
        if item.filename.startswith("ppt/embeddings/") and item.filename.endswith(".xlsx"):
            workbook_tmp = temporary.with_suffix(".xlsx")
            with zipfile.ZipFile(workbook_tmp, "w", zipfile.ZIP_DEFLATED) as workbook_out:
                with zipfile.ZipFile(__import__("io").BytesIO(data), "r") as workbook:
                    for workbook_item in workbook.infolist():
                        workbook_data = workbook.read(workbook_item.filename)
                        if workbook_item.filename == "xl/styles.xml":
                            xml = workbook_data.decode("utf-8")
                            xml = xml.replace("<x:font />", f'<x:font><x:name val="{font_name}" /></x:font>')
                            workbook_data = xml.encode("utf-8")
                        workbook_out.writestr(workbook_item, workbook_data)
            data = workbook_tmp.read_bytes()
            workbook_tmp.unlink()
        target.writestr(item, data)
temporary.replace(path)
