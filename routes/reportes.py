from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from typing import Optional, Literal

# Importamos la lógica de reportes
import reportes as report_logic

# Importamos la autenticación y plantillas
from database import templates
from auth import RequiresLogin

router = APIRouter(
    prefix="/reportes",
    tags=["Reportes"],
    dependencies=[Depends(RequiresLogin)] # ¡Protegemos todas las rutas de reportes!
)

@router.get("/")
def pagina_reportes(request: Request):
    """Muestra la página principal (dashboard) de reportes."""
    return templates.TemplateResponse("reportes.html", {"request": request})

# --- A partir de aquí, adaptamos las rutas de 'app.py' ---

@router.get("/pdf/peliculas-top")
def pdf_peliculas(desde: Optional[str] = None, hasta: Optional[str] = None, limite: int = 10):
    return FileResponse(
        report_logic.pdf_peliculas_top(desde, hasta, limite),
        filename="reporte_peliculas_top.pdf",
        media_type="application/pdf"
    )

@router.get("/pdf/clientes-top")
def pdf_clientes(metrica: Literal["deuda", "alquileres"] = "deuda",
                 desde: Optional[str] = None, hasta: Optional[str] = None,
                 limite: int = 10):
    return FileResponse(
        report_logic.pdf_clientes_top(metrica, desde, hasta, limite),
        filename="reporte_clientes_top.pdf",
        media_type="application/pdf"
    )

@router.get("/pdf/recaudacion")
def pdf_rec(agrupar_por: Literal["dia", "mes", "anio"] = "mes",
            desde: Optional[str] = None, hasta: Optional[str] = None,
            incluir_multa: bool = True):
    return FileResponse(
        report_logic.pdf_recaudacion(agrupar_por, desde, hasta, incluir_multa),
        filename="reporte_recaudacion.pdf",
        media_type="application/pdf"
    )

@router.get("/pdf/stock")
def pdf_st():
    return FileResponse(
        report_logic.pdf_stock(),
        filename="reporte_stock.pdf",
        media_type="application/pdf"
    )

@router.get("/pdf/bajas")
def pdf_bj(estados_baja: str = "Dañada,Perdida"): 
    return FileResponse(
        report_logic.pdf_bajas(estados_baja),
        filename="reporte_bajas.pdf",
        media_type="application/pdf"
    )

@router.get("/pdf/ingresos-por")
def pdf_in_por(grupo: Literal["genero", "clasificacion", "tipo"] = "genero",
               desde: Optional[str] = None, hasta: Optional[str] = None,
               incluir_multa: bool = True):
    return FileResponse(
        report_logic.pdf_ingresos_por(grupo, desde, hasta, incluir_multa),
        filename="reporte_ingresos_por.pdf",
        media_type="application/pdf"
    )