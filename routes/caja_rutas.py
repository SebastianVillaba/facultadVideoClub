from fastapi import APIRouter, Depends, HTTPException, Form, Request, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select, and_, case, func
from decimal import Decimal
from datetime import datetime, date
import json
from datetime import datetime
import pytz

from database import get_db, templates  # Importa get_db y templates de la BD central
import models  # Importa todos los modelos

# Importa las clases específicas que este router necesita
from models import Caja, MovimientoCaja, TipoMovimiento, ConceptoMovimiento, Funcionario 

paraguay_tz = pytz.timezone("America/Asuncion")

router = APIRouter(prefix="/caja", tags=["Caja"])              

# =========================================================
# Helpers
# =========================================================

def ahora_paraguay():
    return datetime.now(paraguay_tz)

def _concepto_id(db: Session, nombre: str, tipo: str | None = None) -> int | None:
    """
    Busca ID_CONCEPTO_MOVIMIENTO por nombre (y opcionalmente por tipo IN/EG).
    nombre/tipo comparados en upper para evitar problemas de mayúsculas.
    """
    q = db.query(ConceptoMovimiento).join(TipoMovimiento)
    q = q.filter(func.upper(ConceptoMovimiento.nombre_concepto) == func.upper(nombre))
    if tipo:
        q = q.filter(func.upper(TipoMovimiento.nombre_tipo_movimiento) == func.upper(tipo))
    c = q.first()
    return c.id_concepto_movimiento if c else None

def _ensure_concepto(db: Session, nombre: str, tipo_nombre: str) -> int:
    """
    Garantiza que exista un concepto (por ejemplo, 'Cierre Parcial' como EGRESO neutrál: monto_base=0).
    Devuelve su id.
    """
    tipo = db.query(TipoMovimiento).filter(func.upper(TipoMovimiento.nombre_tipo_movimiento)==func.upper(tipo_nombre)).first()
    if not tipo:
        tipo = TipoMovimiento(nombre_tipo_movimiento=tipo_nombre)
        db.add(tipo); db.flush()
    c = db.query(ConceptoMovimiento).filter(
        func.upper(ConceptoMovimiento.nombre_concepto)==func.upper(nombre),
        ConceptoMovimiento.id_tipo_movimiento==tipo.id_tipo_movimiento
    ).first()
    if not c:
        c = ConceptoMovimiento(nombre_concepto=nombre, id_tipo_movimiento=tipo.id_tipo_movimiento)
        db.add(c); db.flush()
    return c.id_concepto_movimiento

def _apply_sign(saldo_actual: Decimal, monto: Decimal, is_ingreso: bool) -> Decimal:
    return saldo_actual + monto if is_ingreso else saldo_actual - monto

def calcular_totales_movimientos(id_caja: int, db: Session):
    movimientos = (
        db.query(MovimientoCaja.medio_pago, func.sum(MovimientoCaja.monto_base))
        .filter(MovimientoCaja.id_caja == id_caja, MovimientoCaja.anulado == 0)
        .group_by(MovimientoCaja.medio_pago)
        .all()
    )
    totales = {"EFECTIVO": Decimal("0.00"), "TARJETA": Decimal("0.00"), "TRANSFERENCIA": Decimal("0.00")}
    for medio, total in movimientos:
        medio = (medio or "").upper()
        if medio in totales:
            totales[medio] = total
    return totales

# =========================================================
# 🔹 BASE — Apertura, Estado, Cierre (GET página)
# =========================================================

@router.get("/abrir")
def page_abrir(request: Request, db: Session = Depends(get_db)):
    funcionarios = db.query(Funcionario).all()
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    return templates.TemplateResponse("abrir_caja.html", {"request": request, "funcionarios": funcionarios, "caja": caja})

@router.post("/apertura")
def abrir_caja(
    saldo_inicial: float = Form(...),
    ID_FUNCIONARIO: int = Form(...),
    db: Session = Depends(get_db)
):
    if db.query(Caja).filter(Caja.estado_caja == 1).first():
        raise HTTPException(400, "Ya existe una caja abierta.")
    if not db.get(Funcionario, ID_FUNCIONARIO):
        raise HTTPException(404, "Funcionario no encontrado.")

    saldo_dec = Decimal(str(saldo_inicial))
    nueva = Caja(
        fecha_apertura=ahora_paraguay(),
        saldo_inicio=saldo_dec,
        saldo_final=saldo_dec,
        ID_FUNCIONARIO=ID_FUNCIONARIO,
        estado_caja=1
    )
    db.add(nueva)
    db.commit()
    return RedirectResponse(url="/caja/panel", status_code=303)

@router.get("/estado")
def estado_caja(db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    if not caja:
        return {"abierta": False}

    ing = db.scalar(
        select(func.sum(MovimientoCaja.monto_base))
        .join(ConceptoMovimiento).join(TipoMovimiento)
        .where(
            MovimientoCaja.id_caja == caja.id_caja,
            func.upper(TipoMovimiento.nombre_tipo_movimiento) == "INGRESO",
            MovimientoCaja.anulado == 0
        )
    ) or Decimal(0)

    egr = db.scalar(
        select(func.sum(MovimientoCaja.monto_base))
        .join(ConceptoMovimiento).join(TipoMovimiento)
        .where(
            MovimientoCaja.id_caja == caja.id_caja,
            func.upper(TipoMovimiento.nombre_tipo_movimiento) == "EGRESO",
            MovimientoCaja.anulado == 0
        )
    ) or Decimal(0)

    por_medio = (
        db.query(MovimientoCaja.medio_pago, func.sum(MovimientoCaja.monto_base))
        .filter(MovimientoCaja.id_caja == caja.id_caja, MovimientoCaja.anulado == 0)
        .group_by(MovimientoCaja.medio_pago)
        .all()
    )

    return {
        "abierta": True,
        "id_caja": caja.id_caja,
        "saldo_inicio": float(caja.saldo_inicio),
        "saldo_actual": float(caja.saldo_final or caja.saldo_inicio),
        "ingresos": float(ing),
        "egresos": float(egr),
        "por_medio": {m or "SIN MEDIO": float(v) for m, v in por_medio}
    }

@router.get("/cerrar")
def page_cerrar(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    funcionarios = db.query(Funcionario).all()
    if caja:
        caja.fecha_cierre=ahora_paraguay()
        db.commit()

    return templates.TemplateResponse(
        "cerrar_caja.html",
        {"request": request, "caja": caja, "funcionarios": funcionarios}
    )

@router.get("/listar")
def listar_cajas(request: Request, estado: str = "todas", db: Session = Depends(get_db)):
    q = db.query(Caja).order_by(Caja.fecha_apertura.desc()).limit(10)
    if estado.lower() == "abiertas":
        q = q.filter(Caja.estado_caja == 1)
    elif estado.lower() == "cerradas":
        q = q.filter(Caja.estado_caja == 0)
    cajas = q.all()
    return templates.TemplateResponse(
        "listar_cajas.html",
        {"request": request, "cajas": cajas, "estado": estado.capitalize()}
    )

# =========================================================
#  PANEL CENTRAL
# =========================================================

@router.get("/panel")
def page_panel(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    conceptos = db.query(ConceptoMovimiento).options(joinedload(ConceptoMovimiento.tipo)).all()

    # movimientos (si hay caja abierta)
    movimientos = []
    if caja:
        movimientos = (
            db.query(MovimientoCaja, ConceptoMovimiento, TipoMovimiento)
            .select_from(MovimientoCaja)
            .join(MovimientoCaja.concepto)
            .join(ConceptoMovimiento.tipo)
            .filter(
                MovimientoCaja.id_caja == caja.id_caja,
                MovimientoCaja.anulado == 0
            )
            .order_by(MovimientoCaja.creado_en.desc())
            .all()
        )

    return templates.TemplateResponse("panel_caja.html", {
        "request": request,
        "caja": caja,
        "conceptos": conceptos,
        "movimientos": movimientos
    })

# =========================================================
# MOVIMIENTOS GENERALES + Detalle de pago + Filtros
# =========================================================

def _apply_sign(saldo, monto, ingreso=True):
    return saldo + monto if ingreso else saldo - monto

@router.get("/movimientos")
def page_movimientos(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    conceptos = db.query(ConceptoMovimiento).options(joinedload(ConceptoMovimiento.tipo)).all()
    return templates.TemplateResponse("movimientos.html", {"request": request, "caja": caja, "conceptos": conceptos})

# Registrar nuevo movimiento
@router.post("/{id_caja}/movimiento")
def registrar_movimiento(
    id_caja: int,
    id_concepto_movimiento: int = Form(...),
    monto_original: float = Form(...),
    divisa_original: str = Form("GS"),
    tipo_cambio: float = Form(1),
    medio_pago: str = Form("EFECTIVO"),
    tarjeta_tipo: str | None = Form(None),
    entidad_destino: str | None = Form(None),
    destino: str = Form(""),
    referencia_tipo: str | None = Form(None),
    cierre_parcial: int = Form(0),
    db: Session = Depends(get_db)
):
    
    # Verificar caja activa
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible o cerrada.")

    # Verificar concepto
    concepto = db.get(ConceptoMovimiento, id_concepto_movimiento)
    if not concepto:
        raise HTTPException(404, "Concepto no encontrado.")
    
    # Validaciones básicas
    if tipo_cambio <= 0:
        raise HTTPException(400, "El tipo de cambio debe ser mayor a cero.")
    
    divisas_permitidas = {"GS", "USD", "ARS", "BRL"}

    if divisa_original not in divisas_permitidas:
        raise HTTPException(400, "Divisa no permitida.")

    # Cálculos base
    monto_dec = Decimal(str(monto_original))
    tipo_cambio_dec = Decimal(str(tipo_cambio))
    monto_base = monto_dec * tipo_cambio_dec

    saldo_actual = Decimal(str(caja.saldo_final)) if caja.saldo_final is not None else Decimal(str(caja.saldo_inicio))
    ingreso = concepto.tipo.nombre_tipo_movimiento.upper() == "INGRESO"
    nuevo_saldo = _apply_sign(saldo_actual, monto_base, ingreso)

    nuevo_saldo = nuevo_saldo.quantize(Decimal("0.01"))

    def limpiar(v: str | None) -> str | None:
        return None if v in ("", None) else v

    # Crear movimiento
    mov = MovimientoCaja(
        id_caja=id_caja,
        id_concepto_movimiento=id_concepto_movimiento,
        monto_original=monto_dec,
        divisa_original=divisa_original,
        tipo_cambio=tipo_cambio_dec,
        monto_base=monto_base,
        medio_pago=medio_pago.upper(),
        tarjeta_tipo=limpiar(tarjeta_tipo),
        entidad_destino=limpiar(entidad_destino),
        destino=destino,
        referencia_tipo=referencia_tipo,
        cierre_parcial=cierre_parcial,
        creado_en=ahora_paraguay()
    )

    # Actualizar caja y guardar
    caja.saldo_final = nuevo_saldo
    db.add(mov)
    db.add(caja)
    db.commit()
    db.refresh(caja)

    return RedirectResponse(url="/caja/panel", status_code=303)



# 🔍 JSON con filtros extendidos
@router.get("/movimientos/json")
def movimientos_json(
    id_caja: int = Query(...),
    desde: date | None = None,
    hasta: date | None = None,
    tipo: str | None = None,
    medio: str | None = None,
    concepto_id: int | None = None,
    cierre_parcial: int | None = None,
    divisa_original: str | None = None,
    entidad_destino: str | None = None,
    db: Session = Depends(get_db)
):
    # Base: activos
    q = (
        db.query(MovimientoCaja, ConceptoMovimiento, TipoMovimiento)
        .select_from(MovimientoCaja)
        .join(MovimientoCaja.concepto)
        .join(ConceptoMovimiento.tipo)
        .filter(MovimientoCaja.id_caja == id_caja, MovimientoCaja.anulado == 0)
    )

    # Base: anulados
    q_anulados = (
        db.query(MovimientoCaja, ConceptoMovimiento, TipoMovimiento)
        .select_from(MovimientoCaja)
        .join(MovimientoCaja.concepto)
        .join(ConceptoMovimiento.tipo)
        .filter(MovimientoCaja.id_caja == id_caja, MovimientoCaja.anulado == 1)
    )

    # Filtros dinámicos
    if desde:
        q = q.filter(func.date(MovimientoCaja.creado_en) >= desde)
    if hasta:
        q = q.filter(func.date(MovimientoCaja.creado_en) <= hasta)
    if tipo:
        q = q.filter(func.upper(TipoMovimiento.nombre_tipo_movimiento) == func.upper(tipo))
    if medio:
        q = q.filter(func.upper(MovimientoCaja.medio_pago) == func.upper(medio))
    if concepto_id:
        q = q.filter(MovimientoCaja.id_concepto_movimiento == concepto_id)
    if cierre_parcial is not None:
        q = q.filter(MovimientoCaja.cierre_parcial == cierre_parcial)
    if divisa_original:
        q = q.filter(func.upper(MovimientoCaja.divisa_original) == func.upper(divisa_original))
    if entidad_destino:
        q = q.filter(func.upper(MovimientoCaja.entidad_destino) == func.upper(entidad_destino))

    # Procesar resultados activos
    data = [{
        "id": m.id_movimiento,
        "fecha": m.creado_en.astimezone(paraguay_tz).isoformat() if m.creado_en else None,
        "tipo": t.nombre_tipo_movimiento,
        "concepto": c.nombre_concepto,
        "concepto_id": m.id_concepto_movimiento,
        "medio_pago": m.medio_pago,               
        "divisa_original": m.divisa_original,  
        "entidad_destino": m.entidad_destino,
        "tarjeta_tipo": m.tarjeta_tipo,
        "monto_original": float(m.monto_original),
        "tipo_cambio": float(m.tipo_cambio),
        "monto_base": float(m.monto_base),
        "destino": m.destino,
        "referencia_tipo": m.referencia_tipo,
        "cierre_parcial": m.cierre_parcial
    } for m, c, t in q.order_by(MovimientoCaja.creado_en.desc()).all()]

    # Procesar anulados
    anulados = [{
        "id": m.id_movimiento,
        "fecha": m.creado_en.astimezone(paraguay_tz).isoformat() if m.creado_en else None,
        "tipo": t.nombre_tipo_movimiento,
        "concepto": c.nombre_concepto,
        "medio_pago": m.medio_pago,
        "monto_original": float(m.monto_original),
        "motivo": m.motivo_anulacion,
        "monto_base": m.monto_base,
        "cierre_parcial": m.cierre_parcial
    } for m, c, t in q_anulados.order_by(MovimientoCaja.creado_en.desc()).all()]

    return {"items": data, "anulados": anulados}

# =========================================================
# 🧾 ANULACIÓN Y CIERRE (POST)
# =========================================================

@router.patch("/movimientos/{id_mov}/anular")
def anular_movimiento(id_mov: int, motivo: str = Form(...), db: Session = Depends(get_db)):
    mov = db.get(MovimientoCaja, id_mov)
    if not mov:
        raise HTTPException(404, "Movimiento no encontrado.")
    caja = db.get(Caja, mov.id_caja)
    if caja.estado_caja != 1:
        raise HTTPException(400, "Caja cerrada.")

    ingreso = mov.concepto.tipo.nombre_tipo_movimiento.upper() == "INGRESO"
    signo = Decimal(-1) if ingreso else Decimal(1)
    caja.saldo_final = Decimal(caja.saldo_final or caja.saldo_inicio) + signo * Decimal(mov.monto_base)
    mov.anulado = 1
    mov.motivo_anulacion = (motivo or "")[:255]
    db.commit()
    return {"ok": True, "nuevo_saldo": float(caja.saldo_final)}

# CIERRE PARCIAL (marca el día, no altera saldo por sí mismo; si querés, podés registrar arqueo con monto_base=0)
@router.post("/{id_caja}/cierre-parcial")
def cierre_parcial(
    id_caja: int,
    nota: str = Form("Cierre parcial"),
    db: Session = Depends(get_db)
):
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible.")

    id_concepto_cierre_parcial = _ensure_concepto(db, "Cierre Parcial", "EGRESO")  # tipo EGRESO simbólico
    mov = MovimientoCaja(
        id_caja=id_caja,
        id_concepto_movimiento=id_concepto_cierre_parcial,
        tipo_cambio=Decimal("0.00"),
        monto_original=Decimal("0"),
        monto_base=Decimal("0"),
        destino=nota[:100],
        medio_pago="EFECTIVO",
        cierre_parcial=1,
        creado_en=ahora_paraguay()
    )
    db.add(mov); db.commit()
    return RedirectResponse(url="/caja/panel", status_code=303)

@router.post("/{id_caja}/cierre")
def cerrar_caja(
    request: Request,
    id_caja: int,
    ID_FUNCIONARIO: int = Form(...),
    declarado_efectivo: float = Form(0.0),
    declarado_tarjeta: float = Form(0.0),
    declarado_transferencia: float = Form(0.0),
    db: Session = Depends(get_db)
):
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible.")

    conceptos = db.query(ConceptoMovimiento).options(joinedload(ConceptoMovimiento.tipo)).all()
    ids_ing = [c.id_concepto_movimiento for c in conceptos if c.tipo.nombre_tipo_movimiento.upper() == "INGRESO"]
    ids_egr = [c.id_concepto_movimiento for c in conceptos if c.tipo.nombre_tipo_movimiento.upper() == "EGRESO"]

    sum_ing = db.scalar(
        select(func.sum(MovimientoCaja.monto_base)).where(
            MovimientoCaja.id_caja == id_caja,
            MovimientoCaja.id_concepto_movimiento.in_(ids_ing),
            MovimientoCaja.anulado == 0
        )
    ) or Decimal(0)

    sum_egr = db.scalar(
        select(func.sum(MovimientoCaja.monto_base)).where(
            MovimientoCaja.id_caja == id_caja,
            MovimientoCaja.id_concepto_movimiento.in_(ids_egr),
            MovimientoCaja.anulado == 0
        )
    ) or Decimal(0)

    saldo_teorico = Decimal(caja.saldo_inicio) + sum_ing - sum_egr
    declarado_total = Decimal(str(declarado_efectivo)) + Decimal(str(declarado_tarjeta)) + Decimal(str(declarado_transferencia))

    # Guardar arqueo declarado si tu modelo Caja lo tiene:
    if hasattr(caja, "declarado_efectivo"): caja.declarado_efectivo = Decimal(str(declarado_efectivo))
    if hasattr(caja, "declarado_tarjeta"): caja.declarado_tarjeta = Decimal(str(declarado_tarjeta))
    if hasattr(caja, "declarado_transferencia"): caja.declarado_transferencia = Decimal(str(declarado_transferencia))
    if hasattr(caja, "diferencia"):
        caja.diferencia = declarado_total - saldo_teorico 

    caja.saldo_final = saldo_teorico
    caja.fecha_cierre = func.now()
    caja.estado_caja = 0

    db.commit()
    return templates.TemplateResponse("cerrar_caja.html", {"request": request, "caja": caja, "declarado_total": declarado_total })

# =========================================================
# 📅 Reporte Diario (agrupado por día, indicando si hubo cierre parcial)
# =========================================================

@router.get("/movimientos/diario")
def movimientos_diarios(
    id_caja: int = Query(...),
    desde: date | None = None,
    hasta: date | None = None,
    db: Session = Depends(get_db)
):
    q = db.query(
        func.date(MovimientoCaja.creado_en).label("dia"),
        func.sum(
            case(
                (TipoMovimiento.nombre_tipo_movimiento == "INGRESO", MovimientoCaja.monto_base),
                else_=0
            )
        ).label("ingresos"),
        func.sum(
            case(
                (TipoMovimiento.nombre_tipo_movimiento == "EGRESO", MovimientoCaja.monto_base),
                else_=0
            )
        ).label("egresos"),
        func.max(MovimientoCaja.cierre_parcial).label("hubo_cierre_parcial")
    ).select_from(MovimientoCaja).join(MovimientoCaja.concepto).join(ConceptoMovimiento.tipo).filter(
        MovimientoCaja.id_caja==id_caja,
        MovimientoCaja.anulado==0
    )

    if desde: q = q.filter(func.date(MovimientoCaja.creado_en) >= desde)
    if hasta: q = q.filter(func.date(MovimientoCaja.creado_en) <= hasta)

    q = q.group_by(func.date(MovimientoCaja.creado_en)).order_by(func.date(MovimientoCaja.creado_en).desc())
    rows = q.all()

    out = [{
        "dia": r.dia.isoformat(),
        "ingresos": float(r.ingresos or 0),
        "egresos": float(r.egresos or 0),
        "neto": float((r.ingresos or 0) - (r.egresos or 0)),
        "hubo_cierre_parcial": bool(r.hubo_cierre_parcial or 0)
    } for r in rows]

    return {"resumen": out}

# =========================================================
# 🍭 SUBMÓDULOS — CandyShop, Multas, Gastos (sin romper lógica)
# =========================================================

@router.get("/candyshop")
def page_candyshop(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    return templates.TemplateResponse("candyshop.html", {"request": request, "caja": caja})

@router.post("/candyshop/checkout")
def candyshop_checkout(
    id_caja: int = Form(...),
    monto_original: float = Form(...),
    divisa_original: str = Form("GS"),
    tipo_cambio: float = Form(1),
    medio_pago: str = Form("EFECTIVO"),
    tarjeta_tipo: str | None = Form(None),
    entidad_destino: str | None = Form(None),
    detalle: str = Form("CandyShop"),
    db: Session = Depends(get_db)
):
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible.")
    if (medio_pago or "").upper() == "EFECTIVO" and not divisa_original:
        raise HTTPException(400, "Para EFECTIVO debe indicar 'divisa'.")
    
    if (medio_pago or "").upper() == "TARJETA" and not divisa_original:
        raise HTTPException(400, "Para TARJETA debe indicar 'tarjeta_tipo'.")
    
    if (medio_pago or "").upper() == "TRANSFERENCIA" and not divisa_original:
        raise HTTPException(400, "Para TRANSFERENCIA debe indicar 'entidad_destino'.")

    id_concepto = _concepto_id(db, "Venta", "INGRESO") or _concepto_id(db, "Venta", None)
    if not id_concepto:
        raise HTTPException(400, "Concepto 'Venta' no existe. Cárgalo en Parametrización.")

    monto = Decimal(str(monto_original)) * Decimal(str(tipo_cambio))
    saldo = Decimal(caja.saldo_final or caja.saldo_inicio)
    caja.saldo_final = saldo + monto

    mov = MovimientoCaja(
        id_caja=id_caja,
        id_concepto_movimiento=id_concepto,
        divisa_original=divisa_original,
        monto_base=monto,
        destino=detalle[:100],
        medio_pago=medio_pago.upper(),
        tarjeta_tipo=tarjeta_tipo,
        entidad_destino=entidad_destino,
        referencia_tipo="CANDYSHOP",
        creado_en=ahora_paraguay()
    )
    db.add(mov); db.commit()
    return RedirectResponse(url="/caja/panel", status_code=303)

@router.get("/multas")
def page_multas(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    return templates.TemplateResponse("multas.html", {"request": request, "caja": caja})

@router.post("/multas/registrar")
def multas_registrar(
    id_caja: int = Form(...),
    monto_original: float = Form(...),
    divisa_original: str = Form("GS"),
    tipo_cambio: float = Form(1),
    medio_pago: str = Form("EFECTIVO"),
    tarjeta_tipo: str | None = Form(None),
    entidad_destino: str | None = Form(None),
    motivo: str = Form("Multa por retraso"),
    db: Session = Depends(get_db)
):
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible.")
    if (medio_pago or "").upper() == "EFECTIVO" and not divisa_original:
        raise HTTPException(400, "Para EFECTIVO debe indicar 'divisa'.")
    
    if (medio_pago or "").upper() == "TARJETA" and not divisa_original:
        raise HTTPException(400, "Para TARJETA debe indicar 'tarjeta_tipo'.")
    
    if (medio_pago or "").upper() == "TRANSFERENCIA" and not divisa_original:
        raise HTTPException(400, "Para TRANSFERENCIA debe indicar 'entidad_destino'.")

    id_concepto = _concepto_id(db, "Multa", "INGRESO") or _concepto_id(db, "Multa", None)
    if not id_concepto:
        raise HTTPException(400, "Concepto 'Multa' no existe.")

    monto_dec = Decimal(str(monto_original)) * Decimal(str(tipo_cambio))
    saldo = Decimal(caja.saldo_final or caja.saldo_inicio)
    caja.saldo_final = saldo + monto_dec

    mov = MovimientoCaja(
        id_caja=id_caja,
        id_concepto_movimiento=id_concepto,
        monto_base=monto_dec,
        destino=motivo[:100],
        medio_pago=medio_pago.upper(),
        divisa_original=divisa_original,
        tarjeta_tipo=tarjeta_tipo,
        entidad_destino=entidad_destino,
        referencia_tipo="MULTA",
        creado_en=ahora_paraguay()
    )
    db.add(mov); db.commit()
    return RedirectResponse(url="/caja/panel", status_code=303)

@router.get("/gastos")
def page_gastos(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    return templates.TemplateResponse("gastos.html", {"request": request, "caja": caja})

@router.post("/gastos/registrar")
def gastos_registrar(
    id_caja: int = Form(...),
    monto_original: float = Form(...),
    divisa_original: str = Form("GS"),
    tipo_cambio: float = Form(1),
    medio_pago: str = Form("EFECTIVO"),
    tarjeta_tipo: str | None = Form(None),
    entidad_destino: str | None = Form(None),
    detalle: str = Form("Gasto operativo"),
    
    db: Session = Depends(get_db)
):
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible.")

    # Validar medios
    mp = (medio_pago or "").upper()
    if mp == "EFECTIVO" and not divisa_original:
        raise HTTPException(400, "Para EFECTIVO debe indicar 'divisa'.")
    if mp == "TRANSFERENCIA" and not entidad_destino:
        raise HTTPException(400, "Para TRANSFERENCIA indique 'entidad_destino'.")
    if mp == "TARJETA" and (not tarjeta_tipo or not tarjeta_tipo):
        raise HTTPException(400, "Para TARJETA indique 'tarjeta_tipo'.")

    id_concepto = _concepto_id(db, "Gasto", "EGRESO") or _concepto_id(db, "Gasto", None)
    if not id_concepto:
        raise HTTPException(400, "Concepto 'Gasto' no existe.")

    monto_dec = Decimal(str(monto_original)) * Decimal(str(tipo_cambio))
    saldo = Decimal(caja.saldo_final or caja.saldo_inicio)
    caja.saldo_final = saldo - monto_dec

    mov = MovimientoCaja(
        id_caja=id_caja,
        id_concepto_movimiento=id_concepto,
        monto_base=monto_dec,
        destino=detalle[:100],
        medio_pago=mp,
        divisa_original=divisa_original,
        tarjeta_tipo=tarjeta_tipo,
        entidad_destino=entidad_destino,
        referencia_tipo="GASTO",
        creado_en=ahora_paraguay()
    )
    db.add(mov); db.commit()
    return RedirectResponse(url="/caja/panel", status_code=303)

# =========================================================
# 🎃 PROMOCIÓN HALLOWEEN (server-side validation)
# =========================================================

TIERS_HALLOWEEN = [
    {"min": 3,  "max": 4,   "descuento": 10},
    {"min": 5,  "max": 7,   "descuento": 15},
    {"min": 8,  "max": 10,  "descuento": 20},
    {"min": 11, "max": None, "descuento": 25},
]

def _best_discount(n: int) -> int:
    d = 0
    for t in TIERS_HALLOWEEN:
        ok_min = n >= t["min"]
        ok_max = (t["max"] is None) or (n <= t["max"])
        if ok_min and ok_max:
            d = max(d, t["descuento"])
    return d

@router.get("/promos/halloween")
def page_promo_halloween(request: Request, db: Session = Depends(get_db)):
    caja = db.query(Caja).filter(Caja.estado_caja == 1).first()
    id_concepto_alquiler = _concepto_id(db, "Alquiler", "INGRESO") or _concepto_id(db, "Alquiler", None)

    return templates.TemplateResponse("promo_halloween.html", {
        "request": request,
        "caja": caja,
        "pelis_terror": [
            {"id": 101, "titulo": "El Conjuro", "precio_alquiler": 15000},
            {"id": 102, "titulo": "IT", "precio_alquiler": 15000},
            {"id": 103, "titulo": "Hereditary", "precio_alquiler": 18000},
            {"id": 104, "titulo": "Midsommar", "precio_alquiler": 18000},
            {"id": 105, "titulo": "Smile", "precio_alquiler": 16000},
        ],
        "tiers": TIERS_HALLOWEEN,
        "tiers_json": json.dumps(TIERS_HALLOWEEN),
        "id_concepto_alquiler": id_concepto_alquiler,
        "fecha_hoy": ahora_paraguay().strftime("%d/%m/%Y"),
        "error_param": None if id_concepto_alquiler else "Falta parametrizar CONCEPTO 'Alquiler' como Ingreso."
    })

@router.post("/promos/halloween/checkout")
def promo_halloween_checkout(
    id_caja: int = Form(...),
    id_concepto_movimiento: int = Form(...),  # Alquiler (Ingreso)
    medio_pago: str = Form(...),
    payload_json: str = Form(...),
    divisa_original: str = Form("GS"),
    db: Session = Depends(get_db)
):
    caja = db.get(Caja, id_caja)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(400, "Caja no disponible.")

    concepto = db.get(ConceptoMovimiento, id_concepto_movimiento)
    if not concepto or concepto.tipo.nombre_tipo_movimiento.upper() != "INGRESO":
        raise HTTPException(400, "Concepto inválido para ingreso.")

    # Parse payload del cliente
    try:
        data = json.loads(payload_json)
        items = data.get("items", [])
        cant  = int(data.get("cantidad_total", 0))
    except Exception:
        raise HTTPException(400, "Payload inválido.")

    if not items or cant <= 0:
        raise HTTPException(400, "No hay ítems seleccionados.")

    # Revalidación server-side (simulada). En producción: SELECT a tu tabla de películas.
    precios_oficiales = {
        101: Decimal("15000"),
        102: Decimal("15000"),
        103: Decimal("18000"),
        104: Decimal("18000"),
        105: Decimal("16000"),
    }

    sub = Decimal("0")
    total_qty = 0
    for it in items:
        pid = int(it["id"])
        q   = int(it["cantidad"])
        total_qty += q
        unit = precios_oficiales.get(pid)
        if unit is None:
            raise HTTPException(400, f"Película {pid} no válida.")
        sub += unit * q

    if total_qty != cant:
        raise HTTPException(400, "Cantidad inconsistente con payload.")

    d_pct = _best_discount(total_qty)
    desc  = (sub * Decimal(d_pct) / Decimal(100)).quantize(Decimal("1."))
    tot   = (sub - desc).quantize(Decimal("1."))

    mov = MovimientoCaja(
        id_caja=id_caja,
        id_concepto_movimiento=id_concepto_movimiento,
        monto_base=tot,
        destino=f"Promo Halloween — {total_qty} títulos, desc {d_pct}%",
        medio_pago=medio_pago.upper(),
        divisa_original=divisa_original if (medio_pago or "").upper()=="EFECTIVO" else None,
        creado_en=ahora_paraguay(),
    )

    caja.saldo_final = Decimal(caja.saldo_final or caja.saldo_inicio) + tot

    db.add(mov)
    db.commit()
    return RedirectResponse(url="/caja/panel", status_code=303)
