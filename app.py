import io
import os
import re
import csv
from datetime import datetime

from flask import Flask, Response, render_template_string, request
from openpyxl import Workbook, load_workbook
from playwright.sync_api import sync_playwright

app = Flask(__name__)

ONPE_URL = "https://consultaelectoral.onpe.gob.pe/inicio"


@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    response.headers["X-App-Version"] = "sem04-no-fuente-v2"
    return response

MOCK_DATA = {
    "12345678": {
        "miembro_mesa": "SI",
        "region": "LIMA",
        "provincia": "LIMA",
        "distrito": "MIRAFLORES",
        "local_votacion": "I.E. RICARDO PALMA",
    },
    "87654321": {
        "miembro_mesa": "NO",
        "region": "CUSCO",
        "provincia": "CUSCO",
        "distrito": "WANCHAQ",
        "local_votacion": "I.E. CIENCIAS",
    },
}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Consulta de Miembros de Mesa</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 2rem; background: #f8fafc; }
    .card { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 4px 14px rgba(0,0,0,.08); max-width: 950px; margin: 0 auto; }
    h1 { color: #0f172a; margin-top: 0; }
    .muted { color: #475569; margin-bottom: 1rem; }
    .warning { background: #fff7ed; border: 1px solid #fdba74; padding: .8rem; border-radius: 8px; color: #9a3412; }
    label { display: block; margin: .7rem 0 .35rem; font-weight: bold; color: #334155; }
    input, button { font-size: 1rem; }
    input[type=file], input[type=text] { width: 100%; padding: .6rem; border: 1px solid #cbd5e1; border-radius: 8px; }
    button { margin-top: 1rem; background: #0284c7; border: none; color: white; padding: .7rem 1.2rem; border-radius: 8px; cursor: pointer; }
    button:hover { background: #0369a1; }
    table { width: 100%; border-collapse: collapse; margin-top: 1rem; font-size: .92rem; }
    th, td { border: 1px solid #e2e8f0; padding: .55rem; text-align: left; }
    th { background: #f1f5f9; }
    .top-actions { margin-top: .7rem; }
    .small { font-size: .85rem; color: #475569; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Consulta Electoral por DNI</h1>
    <p class="muted">
      Carga un archivo Excel con una columna <strong>dni</strong> para procesar la consulta.
    </p>
    <form action="/procesar" method="post" enctype="multipart/form-data">
      <label for="archivo">Archivo Excel (.xlsx o .xls)</label>
      <input id="archivo" type="file" name="archivo" accept=".xlsx,.xls" required />

      <button type="submit">Procesar DNI</button>
    </form>
    {% if rows %}
      <div class="top-actions">
        <a href="/descargar?token={{ token }}">Descargar resultado Excel (.xlsx)</a>
      </div>
      <table>
        <thead>
          <tr>
            <th>DNI</th>
            <th>Es miembro de mesa</th>
            <th>Region</th>
            <th>Provincia</th>
            <th>Distrito</th>
            <th>Local de votacion</th>
          </tr>
        </thead>
        <tbody>
          {% for row in rows %}
          <tr>
            <td>{{ row.dni }}</td>
            <td>{{ row.miembro_mesa }}</td>
            <td>{{ row.region }}</td>
            <td>{{ row.provincia }}</td>
            <td>{{ row.distrito }}</td>
            <td>{{ row.local_votacion }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
      <p class="small">Registros procesados: {{ rows|length }}</p>
    {% endif %}
  </div>
</body>
</html>
"""

LAST_RESULTS = {}


def normalize_dni(value):
    raw = str(value).strip()
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 8:
        return digits
    return None


def load_dnis_from_excel(uploaded_file):
    if uploaded_file and uploaded_file.filename:
        filename = str(uploaded_file.filename).strip().lower()
        if not (filename.endswith(".xlsx") or filename.endswith(".xls")):
            raise ValueError("Solo se permiten archivos Excel (.xlsx o .xls).")
        wb = load_workbook(uploaded_file, data_only=True)
        ws = wb.active
    else:
        raise ValueError("Debes subir un archivo Excel.")

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    header = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    try:
        dni_col_idx = header.index("dni")
        data_rows = rows[1:]
    except ValueError:
        dni_col_idx = 0
        data_rows = rows

    dnis = []
    for row in data_rows:
        if row is None:
            continue
        v = row[dni_col_idx] if dni_col_idx < len(row) else None
        dni = normalize_dni(v)
        if dni:
            dnis.append(dni)
    return sorted(set(dnis))


def parse_onpe_body_text(dni, text):
    clean = text.replace("\r", "")
    upper = clean.upper()
    miembro = "SI" if "ERES MIEMBRO DE MESA" in upper and "NO ERES MIEMBRO DE MESA" not in upper else "NO"

    region = provincia = distrito = ""
    local_votacion = ""

    m_ubi = re.search(r"REGI[ÓO]N\s*/\s*PROVINCIA\s*/\s*DISTRITO\s*\n+([^\n]+)", clean, flags=re.IGNORECASE)
    if m_ubi:
        parts = [p.strip() for p in m_ubi.group(1).split("/") if p.strip()]
        if len(parts) >= 3:
            region, provincia, distrito = parts[0], parts[1], parts[2]

    m_local_block = re.search(
        r"Tu local de votaci[oó]n\s*\n+(?:ver\s*\n+)?(?:Mapa\s*\n+)?(.+?)(?:\n+N[°º]\s*de\s*Mesa:|\n+N\s*de\s*Mesa:|\n+Descargar|\n+Croquis)",
        clean,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if m_local_block:
        lines = [ln.strip() for ln in m_local_block.group(1).split("\n") if ln.strip()]
        if lines:
            local_votacion = " | ".join(lines[:3])
    else:
        m_local = re.search(r"MAPA\s*\n+([^\n]+)", clean, flags=re.IGNORECASE)
        if m_local:
            local_votacion = m_local.group(1).strip()

    return {
        "dni": dni,
        "miembro_mesa": miembro,
        "region": region,
        "provincia": provincia,
        "distrito": distrito,
        "local_votacion": local_votacion,
    }


def query_onpe_with_browser(dnis):
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        for dni in dnis:
            try:
                page.goto(ONPE_URL, wait_until="domcontentloaded")
                page.wait_for_selector("input", timeout=15000)

                if page.locator("input").count() == 0:
                    raise RuntimeError("No se detecto input de DNI en el portal.")

                page.locator("input").first.fill(dni)
                if page.locator("button:has-text('Consultar')").count() > 0:
                    page.click("button:has-text('Consultar')")
                else:
                    page.locator("button").first.click()

                try:
                    page.wait_for_selector("text=Nombres y Apellidos", timeout=15000)
                except Exception:
                    page.wait_for_selector("text=Región / Provincia / Distrito", timeout=15000)
                try:
                    page.wait_for_selector("text=Tu local de votación", timeout=8000)
                except Exception:
                    pass

                text = page.inner_text("body")
                rows.append(parse_onpe_body_text(dni, text))
            except Exception:
                rows.append(
                    {
                        "dni": dni,
                        "miembro_mesa": "ERROR",
                        "region": "",
                        "provincia": "",
                        "distrito": "",
                        "local_votacion": "",
                    }
                )
        browser.close()
    return rows


def query_onpe_or_mock(dni):
    if dni in MOCK_DATA:
        row = dict(MOCK_DATA[dni])
        row["dni"] = dni
        return row
    return {
        "dni": dni,
        "miembro_mesa": "NO_DATA",
        "region": "",
        "provincia": "",
        "distrito": "",
        "local_votacion": "",
    }


@app.route("/", methods=["GET"])
def home():
    return render_template_string(HTML_TEMPLATE, rows=None, token="")


@app.route("/procesar", methods=["POST"])
def procesar():
    uploaded_file = request.files.get("archivo")

    try:
        dnis = load_dnis_from_excel(uploaded_file)
    except Exception as exc:
        return Response(f"Error al leer entrada: {exc}", status=400)

    use_browser_scraper = os.getenv("USE_BROWSER_SCRAPER", "false").lower() == "true"
    if use_browser_scraper:
        rows = query_onpe_with_browser(dnis)
    else:
        rows = [query_onpe_or_mock(dni) for dni in dnis]
    token = datetime.now().strftime("%Y%m%d%H%M%S")
    LAST_RESULTS[token] = rows
    return render_template_string(HTML_TEMPLATE, rows=rows, token=token)


@app.route("/descargar", methods=["GET"])
def descargar():
    token = request.args.get("token", "")
    if token not in LAST_RESULTS:
        return Response("No hay resultados para descargar.", status=404)

    data = LAST_RESULTS[token]

    wb = Workbook()
    ws = wb.active
    ws.title = "resultado"

    header_keys = ["dni", "miembro_mesa", "region", "provincia", "distrito", "local_votacion"]
    headers = ["DNI", "MIEMBRO_MESA", "REGION", "PROVINCIA", "DISTRITO", "LOCAL_VOTACION"]
    ws.append(headers)
    for row in data:
        ws.append([row.get(key, "") for key in header_keys])

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return Response(
        out.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="resultado_{token}.xlsx"'},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
