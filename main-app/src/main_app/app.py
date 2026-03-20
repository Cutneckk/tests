from fastapi import FastAPI, UploadFile, File
from fastapi.responses import StreamingResponse
import io
import re
from collections import defaultdict
import openpyxl

app = FastAPI()


@app.post("/public/report/export")
async def export_report(file: UploadFile = File(...)):
    total_count = defaultdict(int)
    lines_count = defaultdict(list)
    all_forms = set()

    content = await file.read()
    text = content.decode('utf-8-sig').replace('\ufeff', '')
    lines = text.split('\r\n') if '\r\n' in text else text.split('\n')
    lines = [l for l in lines if l.strip() or l == '']

    for line_num, line in enumerate(lines, 1):
        words = re.findall(r'[а-яА-ЯёЁ]+', line.lower())

        line_forms = defaultdict(int)
        for word in words:
            line_forms[word] += 1
            total_count[word] += 1
            all_forms.add(word)

        for form in all_forms:
            if len(lines_count[form]) < line_num:
                lines_count[form].append(0)

        for form, cnt in line_forms.items():
            lines_count[form][-1] = cnt

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Статистика"

    ws.append(["Словоформа", "Всего", "По строкам"])

    for form in sorted(total_count.keys()):
        current_len = len(lines_count[form])
        if current_len < len(lines):
            lines_count[form].extend([0] * (len(lines) - current_len))

        counts_str = ",".join(map(str, lines_count[form]))
        ws.append([form, total_count[form], counts_str])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=report.xlsx"}
    )


