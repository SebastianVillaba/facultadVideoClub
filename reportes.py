from __future__ import annotations
import tempfile
from typing import Optional, Literal, List
from sqlalchemy import text
from reportes_db import motor, filtro_fechas, COL

from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Fuente con soporte para acentos si está instalada, si no usa Helvetica
try:
    pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    FUENTE = "DejaVu"
except Exception:
    FUENTE = "Helvetica"

PRIMARIO = HexColor("#0ea5e9")
SUAVE = HexColor("#6b7280")

estilos = getSampleStyleSheet()
estilos.add(ParagraphStyle(name="TituloXL", fontName=FUENTE, fontSize=20, leading=24, textColor=PRIMARIO, spaceAfter=12))
estilos.add(ParagraphStyle(name="Meta", fontName=FUENTE, fontSize=9, textColor=SUAVE))

def _encabezado(canvas, doc, titulo:str):
    canvas.saveState()
    canvas.setFillColor(PRIMARIO); canvas.rect(0, A4[1]-30, A4[0], 30, stroke=0, fill=1)
    canvas.setFillColor(white); canvas.setFont(FUENTE, 12); canvas.drawString(1.5*cm, A4[1]-20, "Videoclub – Reportes")
    canvas.setFont(FUENTE, 10); canvas.drawRightString(A4[0]-1.5*cm, A4[1]-20, titulo)
    canvas.restoreState()

def _pie_pagina(canvas, doc):
    canvas.saveState(); canvas.setFillColor(SUAVE); canvas.setFont(FUENTE, 8)
    canvas.drawRightString(A4[0]-1.5*cm, 1.2*cm, f"Página {doc.page}"); canvas.restoreState()

def _construir(nombre_archivo:str, historia, titulo:str):
    doc = SimpleDocTemplate(nombre_archivo, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=1.5*cm)
    def primera(canvas,doc): _encabezado(canvas,doc,titulo); _pie_pagina(canvas,doc)
    def siguientes(canvas,doc): _encabezado(canvas,doc,titulo); _pie_pagina(canvas,doc)
    doc.build(historia, onFirstPage=primera, onLaterPages=siguientes); return nombre_archivo

def _tabla(datos, anchos=None):
    t = Table(datos, colWidths=anchos)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0), PRIMARIO),("TEXTCOLOR",(0,0),(-1,0), white),
        ("FONT",(0,0),(-1,0), FUENTE),("FONTSIZE",(0,0),(-1,0),10),
        ("FONT",(0,1),(-1,-1), FUENTE),("FONTSIZE",(0,1),(-1,-1),9),
        ("ALIGN",(1,1),(-1,-1),"RIGHT"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [HexColor('#f8fafc'), white]),
        ("GRID",(0,0),(-1,-1),0.25, HexColor('#e5e7eb')),
        ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
    ])); return t

def _barras(categorias:List[str], valores:List[float], ancho=400, alto=180, etiqueta_y=""):
    d = Drawing(ancho, alto); bc = VerticalBarChart()
    bc.x = 40; bc.y = 20; bc.width = ancho-80; bc.height = alto-60; bc.data = [valores]
    bc.valueAxis.valueMin = 0; bc.categoryAxis.categoryNames = categorias
    bc.barLabelFormat = "%.0f"; bc.barLabels.nudge = 6; bc.barLabels.fontName = FUENTE; bc.barLabels.fontSize = 8
    bc.bars[0].fillColor = PRIMARIO; d.add(bc)
    if etiqueta_y: d.add(String(5, alto/2, etiqueta_y, fontName=FUENTE, fontSize=9, fillColor=SUAVE, angle=90))
    return d

def _torta(etiquetas:List[str], valores:List[float], ancho=380, alto=200):
    d = Drawing(ancho, alto); p = Pie()
    p.x = 140; p.y = 10; p.width = 200; p.height = 200; p.data = valores
    p.labels = [f"{l} ({v:.0f})" for l,v in zip(etiquetas, valores)]; p.slices.strokeWidth = 0.5
    d.add(p); return d

# 1) Películas más alquiladas
def pdf_peliculas_top(desde:Optional[str], hasta:Optional[str], limite:int):
    a, au, u, p = COL["alquileres"], COL["alquiler_uni"], COL["unidades"], COL["peliculas"]
    q = f"""
        SELECT P.{p['titulo']} AS TITULO, COUNT(AU.{au['alq']}) AS TOTAL
        FROM {a['tbl']} A
        JOIN {au['tbl']} AU ON AU.{au['alq']} = A.{a['id']}
        JOIN {u['tbl']} U ON U.{u['id']} = AU.{au['uni']}
        JOIN {p['tbl']} P ON P.{p['id']} = U.{u['pelicula']}
        WHERE (:d1 IS NULL OR A.{a['fecha']} >= :d1)
          AND (:d2 IS NULL OR A.{a['fecha']} <= :d2)
        GROUP BY P.{p['titulo']}
        ORDER BY TOTAL DESC
        LIMIT :limite
    """
    parametros = {**filtro_fechas(desde, hasta), "limite": limite}
    with motor.begin() as conn:
        filas = conn.execute(text(q), parametros).all()
    titulos = [r[0] for r in filas]; totales = [float(r[1]) for r in filas]

    historia = [Paragraph("Películas más alquiladas", estilos["TituloXL"]),
                Paragraph(f"Rango: {desde or '-'} a {hasta or '-'} | Límite: {limite}", estilos["Meta"]), Spacer(1,8)]
    historia.append(_tabla([["Título","Alquileres"]] + [[t,int(v)] for t,v in zip(titulos, totales)], [260,90]))
    historia.append(Spacer(1,12)); historia.append(_barras(titulos, totales, etiqueta_y="Alquileres"))
    fn = tempfile.mktemp(suffix=".pdf"); return _construir(fn, historia, "Top películas")

# 2) Clientes con más deuda o más alquileres
def pdf_clientes_top(metrica:"Literal['deuda','alquileres']", desde:Optional[str], hasta:Optional[str], limite:int):
    a, au, c = COL["alquileres"], COL["alquiler_uni"], COL["clientes"]
    ordenar = "DEUDA DESC" if metrica == "deuda" else "TOTAL DESC"
    q = f"""
        SELECT CONCAT(C.{c['nombre']}, ' ', COALESCE(C.{c['apellido']},'')) AS CLIENTE,
               COUNT(DISTINCT A.{a['id']}) AS TOTAL,
               SUM(CASE WHEN COALESCE(AU.{au['multa_pagada']},0)=0 AND COALESCE(AU.{au['multa_exon']},0)=0
                        THEN COALESCE(AU.{au['multa']},0) ELSE 0 END) AS DEUDA
        FROM {a['tbl']} A
        JOIN {c['tbl']} C ON C.{c['id']} = A.{a['cliente']}
        LEFT JOIN {au['tbl']} AU ON AU.{au['alq']} = A.{a['id']}
        WHERE (:d1 IS NULL OR A.{a['fecha']} >= :d1)
          AND (:d2 IS NULL OR A.{a['fecha']} <= :d2)
        GROUP BY CLIENTE
        ORDER BY {ordenar}
        LIMIT :limite
    """
    with motor.begin() as conn:
        filas = conn.execute(text(q), filtro_fechas(desde, hasta) | {"limite":limite}).all()
    nombres = [r[0] for r in filas]; totales = [float(r[1]) for r in filas]; deudas = [float(r[2] or 0) for r in filas]

    historia = [Paragraph("Clientes destacados", estilos["TituloXL"]),
                Paragraph(f"Métrica: {'Deuda' if metrica=='deuda' else 'Alquileres'} | Rango: {desde or '-'} a {hasta or '-'}", estilos["Meta"]), Spacer(1,8)]
    historia.append(_tabla([["Cliente","Alquileres","Deuda (Gs)"]] + [[n,int(t),round(d,0)] for n,t,d in zip(nombres, totales, deudas)], [240,60,70]))
    historia.append(Spacer(1,12)); historia.append(_barras(nombres, deudas if metrica=='deuda' else totales, etiqueta_y=("Deuda" if metrica=='deuda' else "Alquileres")))
    fn = tempfile.mktemp(suffix=".pdf"); return _construir(fn, historia, "Top clientes")

# 3) Recaudación por período (día/mes/año)
def pdf_recaudacion(agrupar_por:"Literal['dia','mes','anio']", desde:Optional[str], hasta:Optional[str], incluir_multa:bool):
    a, au = COL["alquileres"], COL["alquiler_uni"]
    periodo = {"dia": f"DATE(A.{a['fecha']})",
               "mes": f"DATE_FORMAT(A.{a['fecha']}, '%Y-%m-01')",
               "anio": f"DATE_FORMAT(A.{a['fecha']}, '%Y-01-01')"}[agrupar_por]
    multa_pagada = f"SUM(CASE WHEN COALESCE(AU.{au['multa_pagada']},0)=1 THEN COALESCE(AU.{au['multa']},0) ELSE 0 END)"
    monto = f"SUM(COALESCE(A.{a['monto']},0)) + {multa_pagada}" if incluir_multa else f"SUM(COALESCE(A.{a['monto']},0))"
    q = f"""
        SELECT {periodo} AS PERIODO, ROUND({monto},2) AS INGRESOS
        FROM {a['tbl']} A
        LEFT JOIN {au['tbl']} AU ON AU.{au['alq']} = A.{a['id']}
        WHERE (:d1 IS NULL OR A.{a['fecha']} >= :d1)
          AND (:d2 IS NULL OR A.{a['fecha']} <= :d2)
        GROUP BY PERIODO
        ORDER BY PERIODO
    """
    with motor.begin() as conn:
        filas = conn.execute(text(q), filtro_fechas(desde, hasta)).all()
    periodos = [str(r[0]) for r in filas]; ingresos = [float(r[1] or 0) for r in filas]

    historia = [Paragraph("Recaudación por período", estilos["TituloXL"]),
                Paragraph(f"Agrupado por: {agrupar_por} | Incluye multa pagada: {incluir_multa}", estilos["Meta"]), Spacer(1,8)]
    historia.append(_tabla([["Período","Ingresos (Gs)"]] + [[p, round(v,0)] for p,v in zip(periodos, ingresos)], [140,120]))
    historia.append(Spacer(1,12)); historia.append(_barras(periodos, ingresos, etiqueta_y="Ingresos (Gs)"))
    fn = tempfile.mktemp(suffix=".pdf"); return _construir(fn, historia, "Recaudación")

# 4) Estado de stock (por estado de unidad)
def pdf_stock():
    u, eu, p = COL["unidades"], COL["estado_unidad"], COL["peliculas"]
    q = f"""
        SELECT P.{p['titulo']} AS TITULO, E.{eu['nombre']} AS ESTADO, COUNT(*) AS UNIDADES
        FROM {u['tbl']} U
        JOIN {p['tbl']} P ON P.{p['id']} = U.{u['pelicula']}
        JOIN {eu['tbl']} E ON E.{eu['id']} = U.{u['estado_id']}
        GROUP BY TITULO, ESTADO
        ORDER BY TITULO, ESTADO
    """
    with motor.begin() as conn:
        filas = conn.execute(text(q)).all()
    filas_tabla = [[r[0], r[1], int(r[2])] for r in filas]
    totales_por_estado = {}
    for _, est, n in filas_tabla:
        totales_por_estado[est] = totales_por_estado.get(est,0)+n
    etiquetas = list(totales_por_estado.keys()); valores = [totales_por_estado[k] for k in etiquetas]

    historia = [Paragraph("Estado de stock de unidades", estilos["TituloXL"]),
                Paragraph("Distribución por película y estado de unidad.", estilos["Meta"]), Spacer(1,8)]
    historia.append(_tabla([["Película","Estado","Unidades"]] + filas_tabla, [200,90,50]))
    historia.append(Spacer(1,12)); historia.append(_torta(etiquetas, valores))
    fn = tempfile.mktemp(suffix=".pdf"); return _construir(fn, historia, "Stock")

# 5) Unidades dadas de baja (o estados similares que indiques)
def pdf_bajas(estados_baja:str):
    u, eu, p = COL["unidades"], COL["estado_unidad"], COL["peliculas"]
    estados = [e.strip() for e in estados_baja.split(",") if e.strip()]
    marcadores = ",".join([f":s{i}" for i in range(len(estados))])
    parametros = {f"s{i}": v for i,v in enumerate(estados)}
    q = f"""
        SELECT P.{p['titulo']} AS TITULO, U.{u['id']} AS ID_UNIDAD, E.{eu['nombre']} AS ESTADO
        FROM {u['tbl']} U
        JOIN {p['tbl']} P ON P.{p['id']} = U.{u['pelicula']}
        JOIN {eu['tbl']} E ON E.{eu['id']} = U.{u['estado_id']}
        WHERE E.{eu['nombre']} IN ({marcadores})
        ORDER BY TITULO
    """
    with motor.begin() as conn:
        filas = conn.execute(text(q), parametros).all()
    filas_tabla = [[r[0], int(r[1]), r[2]] for r in filas]
    historia = [Paragraph("Unidades dadas de baja", estilos["TituloXL"]),
                Paragraph(f"Estados considerados: {', '.join(estados)}", estilos["Meta"]), Spacer(1,8)]
    historia.append(_tabla([["Película","ID Unidad","Estado"]] + filas_tabla, [200,70,70]))
    fn = tempfile.mktemp(suffix=".pdf"); return _construir(fn, historia, "Bajas")

# 6) Ingresos por género / clasificación / tipo de película
def pdf_ingresos_por(grupo:"Literal['genero','clasificacion','tipo']", desde:Optional[str], hasta:Optional[str], incluir_multa:bool):
    a, au, u, p = COL["alquileres"], COL["alquiler_uni"], COL["unidades"], COL["peliculas"]
    cat = COL["genero"] if grupo == "genero" else COL["clasificacion"] if grupo == "clasificacion" else COL["tipo_pelicula"]
    peli_fk = p["genero"] if grupo=="genero" else p["clas"] if grupo=="clasificacion" else p["tipo"]
    multa_pagada = f"SUM(CASE WHEN COALESCE(AU.{au['multa_pagada']},0)=1 THEN COALESCE(AU.{au['multa']},0) ELSE 0 END)"
    monto = f"SUM(COALESCE(A.{a['monto']},0)) + {multa_pagada}" if incluir_multa else f"SUM(COALESCE(A.{a['monto']},0))"
    q = f"""
        SELECT C.{cat['nombre']} AS GRUPO, ROUND({monto},2) AS INGRESOS
        FROM {a['tbl']} A
        JOIN {au['tbl']} AU ON AU.{au['alq']} = A.{a['id']}
        JOIN {u['tbl']} U ON U.{u['id']} = AU.{au['uni']}
        JOIN {p['tbl']} P ON P.{p['id']} = U.{u['pelicula']}
        JOIN {cat['tbl']} C ON C.{cat['id']} = P.{peli_fk}
        WHERE (:d1 IS NULL OR A.{a['fecha']} >= :d1)
          AND (:d2 IS NULL OR A.{a['fecha']} <= :d2)
        GROUP BY GRUPO
        ORDER BY INGRESOS DESC
    """
    with motor.begin() as conn:
        filas = conn.execute(text(q), filtro_fechas(desde, hasta)).all()
    etiquetas = [r[0] for r in filas]; valores = [float(r[1] or 0) for r in filas]

    historia = [Paragraph(f"Ingresos por {grupo}", estilos["TituloXL"]),
                Paragraph(f"Incluye multa pagada: {incluir_multa} | Rango: {desde or '-'} a {hasta or '-'}", estilos["Meta"]), Spacer(1,8)]
    historia.append(_tabla([[grupo.capitalize(),"Ingresos (Gs)"]] + [[l, round(v,0)] for l,v in zip(etiquetas, valores)], [200,120]))
    historia.append(Spacer(1,12)); historia.append(_barras(etiquetas, valores, etiqueta_y="Ingresos (Gs)"))
    fn = tempfile.mktemp(suffix=".pdf"); return _construir(fn, historia, "Ingresos por categoría")
