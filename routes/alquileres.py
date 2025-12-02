from fastapi import APIRouter, Depends, Request, Form, Query, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session, joinedload
from datetime import date
from sqlalchemy import select

from database import get_db, templates
import models
import schemas
import crud_alquiler
from auth import RequiresLogin # importar la dependencia de sesión

router = APIRouter(
    prefix="/alquileres",
    tags=["Alquileres"]
)

@router.get("/registrar")
def form_registrar_alquiler(
    request: Request,
    cliente_id: int = Query(...),
    db: Session = Depends(get_db),
    user_id: int = Depends(RequiresLogin)
):
    # 1. Validar Caja Abierta
    caja_abierta = db.query(models.Caja).filter(models.Caja.estado_caja == 1).first()
    if not caja_abierta:
        return templates.TemplateResponse("registrar_alquiler.html", {
            "request": request, "cliente": {}, "funcionario": {}, "caja": {}, "unidades_disponibles": [],
            "error": "No hay ninguna caja abierta. Por favor, abra una caja antes de registrar un alquiler."
        })

    # 2. Validar Cliente
    cliente = db.get(models.Cliente, cliente_id)
    if not cliente or not cliente.ACTIVO: #type:ignore
        # Redirige de vuelta a la lista si el cliente no es válido
        return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)

    # 3. Obtener Funcionario (basado en el usuario logueado)
    usuario_logueado = db.get(models.Usuario, user_id)
    if not usuario_logueado or not usuario_logueado.ID_FUNCIONARIO: #type:ignore
        return templates.TemplateResponse("registrar_alquiler.html", {
            "request": request, "cliente": cliente, "funcionario": {}, "caja": caja_abierta, "unidades_disponibles": [],
            "error": "Tu cuenta de usuario no está vinculada a un registro de Funcionario."
        })
    funcionario = usuario_logueado.funcionario

    # 4. Obtener Unidades Disponibles (con el nombre de la película)
    id_estado_disponible = db.query(models.EstadoUnidad).filter(models.EstadoUnidad.nombre_estado.ilike('disponible')).first().id_estado_unidad #type: ignore

    unidades_disponibles = db.query(models.Unidad).options(
        joinedload(models.Unidad.pelicula) # Para acceder a pelicula.titulo
    ).filter(models.Unidad.id_estado_unidad == id_estado_disponible).all()

    return templates.TemplateResponse("registrar_alquiler.html", {
        "request": request,
        "cliente": cliente,
        "funcionario": funcionario,
        "caja": caja_abierta,
        "unidades_disponibles": unidades_disponibles,
        "error": None
    })

@router.post("/registrar")
def procesar_alquiler_form(
    request: Request,
    id_cliente: int = Form(...),
    id_funcionario: int = Form(...),
    id_unidad: int = Form(...),
    id_caja_abierta: int = Form(...),
    db: Session = Depends(get_db),
    user_id: int = Depends(RequiresLogin)
):
    # 1. Empaquetar los datos del formulario en el schema Pydantic
    alquiler_data = schemas.AlquilerCreate(
        id_cliente=id_cliente,
        id_funcionario=id_funcionario,
        id_unidad=id_unidad,
        id_caja_abierta=id_caja_abierta
    )

    try:
        # 2. Llamar a la lógica CRUD (la misma que usaste en /docs)
        crud_alquiler.registrar_nuevo_alquiler(db, alquiler_data)
    
    except HTTPException as e:
        # 3. Si el CRUD falla, recarga la página mostrando el error
        # (Re-cargamos los datos necesarios para la plantilla)
        cliente = db.get(models.Cliente, id_cliente)
        funcionario = db.get(models.Funcionario, id_funcionario)
        caja_abierta = db.get(models.Caja, id_caja_abierta)
        id_estado_disponible = db.query(models.EstadoUnidad).filter(models.EstadoUnidad.nombre_estado.ilike('disponible')).first().id_estado_unidad
        unidades_disponibles = db.query(models.Unidad).options(
            joinedload(models.Unidad.pelicula)
        ).filter(models.Unidad.id_estado_unidad == id_estado_disponible).all()

        return templates.TemplateResponse("registrar_alquiler.html", {
            "request": request,
            "cliente": cliente,
            "funcionario": funcionario,
            "caja": caja_abierta,
            "unidades_disponibles": unidades_disponibles,
            "error": e.detail # <-- ¡Mostramos el error!
        })

    # 4. Si todo sale bien, redirige al panel de caja
    return RedirectResponse(url="/caja/panel", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/devolucion")
def form_registrar_devolucion(
    request: Request,
    db: Session = Depends(get_db),
    user_id: int = Depends(RequiresLogin)
):
    caja_abierta = db.query(models.Caja).filter(models.Caja.estado_caja == 1).first()
    
    # Obtenemos los estados (Disponible, Dañada, Perdida, etc.) para el <select>
    estados_unidad = db.query(models.EstadoUnidad).all()
    
    return templates.TemplateResponse("registrar_devolucion.html", {
        "request": request,
        "caja": caja_abierta,
        "estados_unidad": estados_unidad
    })

@router.post("/devolucion")
def procesar_devolucion_form(
    request: Request,
    id_caja_abierta: int = Form(...),
    id_unidad: int = Form(...),
    id_estado_unidad_devuelta: int = Form(...),
    observaciones: str = Form(None),
    db: Session = Depends(get_db),
    user_id: int = Depends(RequiresLogin)
):
    devolucion_data = schemas.DevolucionCreate(
        id_unidad=id_unidad,
        id_caja_abierta=id_caja_abierta,
        id_estado_unidad_devuelta=id_estado_unidad_devuelta,
        observaciones=observaciones
    )
    
    try:
        resultado = crud_alquiler.registrar_devolucion(db, devolucion_data)
        
        # Recargamos los datos para el template de éxito
        caja_abierta = db.query(models.Caja).filter(models.Caja.estado_caja == 1).first()
        estados_unidad = db.query(models.EstadoUnidad).all()
        
        return templates.TemplateResponse("registrar_devolucion.html", {
            "request": request,
            "caja": caja_abierta,
            "estados_unidad": estados_unidad,
            "exito": f"Devolución registrada para Alquiler ID {resultado['alquiler'].id_alquiler}. Multa cobrada: Gs. {resultado['multa_cobrada']}"
        })

    except HTTPException as e:
        # Recargamos los datos para el template de error
        caja_abierta = db.query(models.Caja).filter(models.Caja.estado_caja == 1).first()
        estados_unidad = db.query(models.EstadoUnidad).all()
        
        return templates.TemplateResponse("registrar_devolucion.html", {
            "request": request,
            "caja": caja_abierta,
            "estados_unidad": estados_unidad,
            "error": e.detail
        })
    

@router.get("/")
def listar_alquileres(
    request: Request,
    db: Session = Depends(get_db),
    user_id: int = Depends(RequiresLogin)
):
    stmt = (
        select(
            models.Alquiler,
            models.Cliente,
            models.Funcionario,
            models.Unidad.id_unidad,
            models.Pelicula.titulo,
            models.alquiler_unidad_association.c.FECHA_ESPERADA,
            models.alquiler_unidad_association.c.FECHA_DEVOLUCION
        )
        .join(models.Cliente, models.Alquiler.id_cliente == models.Cliente.ID_CLIENTE)
        .join(models.Funcionario, models.Alquiler.id_funcionario == models.Funcionario.ID_FUNCIONARIO)
        .join(models.alquiler_unidad_association, models.Alquiler.id_alquiler == models.alquiler_unidad_association.c.alquileres_ID_ALQUILER)
        .join(models.Unidad, models.alquiler_unidad_association.c.unidades_ID_UNIDAD == models.Unidad.id_unidad)
        .join(models.Pelicula, models.Unidad.id_pelicula == models.Pelicula.id_pelicula)
        .order_by(models.Alquiler.fecha_inicio.desc())
    )
    
    resultados = db.execute(stmt).all()
    
    alquileres_procesados = []
    hoy = date.today()
    
    for alq, cliente, func, unidad_id, peli_titulo, f_esperada, f_devolucion in resultados:
        
        esta_vencido = (alq.estado_alquiler == "Activo" and f_esperada < hoy)
        
        alquileres_procesados.append({
            "alquiler": alq,
            "cliente": cliente,
            "funcionario": func,
            "unidad_id": unidad_id,
            "pelicula_titulo": peli_titulo,
            "fecha_esperada": f_esperada,
            "fecha_devolucion": f_devolucion,
            "esta_vencido": esta_vencido
        })

    return templates.TemplateResponse("alquileres_lista.html", {
        "request": request,
        "alquileres": alquileres_procesados
    })