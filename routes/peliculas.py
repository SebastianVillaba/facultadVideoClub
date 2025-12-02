from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import date # Asegúrate de importar 'date'

from database import get_db
import models as db_models
import schemas
# No necesitamos 'get_current_user_session' porque eliminamos el login

router = APIRouter(
    prefix="/peliculas",
    tags=["Películas"]
)

# --- Módulo 1: Registrar nuevas películas (VERSIÓN CORREGIDA) ---
@router.post("/", response_model=schemas.Pelicula)
def registrar_pelicula(
    pelicula: schemas.PeliculaCreate, 
    db: Session = Depends(get_db)
):
    # 1. Extraer los IDs de los actores
    actor_ids = pelicula.actores or []
    
    # 2. Crear el dict de película sin los actores
    pelicula_data = pelicula.dict(exclude={"actores"})
    
    # --- MODIFICACIÓN DE LÓGICA ---
    # Creamos el objeto primero
    db_pelicula = db_models.Pelicula(**pelicula_data)
    
    # Asignamos 'activo' explícitamente al objeto
    db_pelicula.activo = True 
    # --- FIN DE LA MODIFICACIÓN ---

    # 3. Buscar los actores en la BD y asociarlos
    if actor_ids:
        actores = db.query(db_models.Actor).filter(db_models.Actor.id_actor.in_(actor_ids)).all()
        db_pelicula.actores = actores
    
    # 4. Guardar
    db.add(db_pelicula)
    db.commit()
    db.refresh(db_pelicula)
    return db_pelicula


@router.put("/{id_pelicula}", response_model=schemas.Pelicula)
def actualizar_pelicula(
    id_pelicula: int,
    pelicula_data: schemas.PeliculaUpdate, 
    db: Session = Depends(get_db)
):
    """
    Actualiza los detalles de una película existente.
    """
    db_pelicula = db.query(db_models.Pelicula).filter(db_models.Pelicula.id_pelicula == id_pelicula).first()
    if db_pelicula is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")

    # 1. Extraer los IDs de actores
    actor_ids = pelicula_data.actores or []
    
    # 2. Obtener datos del schema sin los actores
    update_data = pelicula_data.dict(exclude_unset=True, exclude={"actores"})

    # 3. Actualizar campos simples
    for key, value in update_data.items():
        setattr(db_pelicula, key, value)
        
    # 4. Actualizar la relación de actores
    if actor_ids:
        actores = db.query(db_models.Actor).filter(db_models.Actor.id_actor.in_(actor_ids)).all()
        db_pelicula.actores = actores
    else:
        # Si la lista de actores viene vacía, limpia la relación
        db_pelicula.actores = []
        
    # 5. Guardar
    db.commit()
    db.refresh(db_pelicula)
    return db_pelicula


@router.get("/{id_pelicula}", response_model=schemas.Pelicula)
def obtener_pelicula_por_id(
    id_pelicula: int, 
    db: Session = Depends(get_db)
):
    """
    Obtiene toda la información de una película específica por su ID,
    incluyendo sus relaciones (género, director, etc.).
    """
    db_pelicula = db.query(db_models.Pelicula).options(
        joinedload(db_models.Pelicula.genero),
        joinedload(db_models.Pelicula.director),
        joinedload(db_models.Pelicula.clasificacion),
        joinedload(db_models.Pelicula.idioma),
        joinedload(db_models.Pelicula.tipo_pelicula),
        joinedload(db_models.Pelicula.actores) # Cargar actores
    ).filter(db_models.Pelicula.id_pelicula == id_pelicula).first()
    
    if db_pelicula is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
        
    return db_pelicula


@router.get("/{id_pelicula}/unidades/", response_model=List[schemas.Unidad])
def obtener_unidades_por_pelicula(
    id_pelicula: int,
    db: Session = Depends(get_db)
):
    """
    Obtiene la lista de todas las unidades físicas (inventario)
    para una película específica, incluyendo el estado de cada unidad.
    """
    db_pelicula = db.query(db_models.Pelicula).filter(db_models.Pelicula.id_pelicula == id_pelicula).first()
    if not db_pelicula:
        raise HTTPException(status_code=404, detail="Película no encontrada")

    unidades = db.query(db_models.Unidad).options(
        joinedload(db_models.Unidad.estado) 
    ).filter(db_models.Unidad.id_pelicula == id_pelicula).all()
    
    return unidades

# --- Módulo 2: Administrar unidades físicas ---
@router.post("/unidades/", response_model=schemas.Unidad)
def registrar_unidad_fisica(
    unidad: schemas.UnidadCreate, 
    db: Session = Depends(get_db)
):
    db_pelicula = db.query(db_models.Pelicula).filter(db_models.Pelicula.id_pelicula == unidad.id_pelicula).first()
    if not db_pelicula:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    
    db_unidad = db_models.Unidad(**unidad.dict())
    db.add(db_unidad)
    db.commit()
    db.refresh(db_unidad)
    
    return db_unidad
    

# --- Módulo 3: Modificar disponibilidad (estado) de unidades ---
@router.patch("/unidades/{id_unidad}/estado", response_model=schemas.Unidad)
def modificar_estado_unidad(
    id_unidad: int,
    update_data: schemas.UnidadEstadoUpdate,
    db: Session = Depends(get_db)
):
    db_unidad = db.query(db_models.Unidad).filter(db_models.Unidad.id_unidad == id_unidad).first()
    if not db_unidad:
        raise HTTPException(status_code=404, detail="Unidad física no encontrada")
    
    db_estado = db.query(db_models.EstadoUnidad).filter(db_models.EstadoUnidad.id_estado_unidad == update_data.id_estado_unidad).first()
    if not db_estado:
        raise HTTPException(status_code=404, detail="ID de estado no válido")

    db_unidad.id_estado_unidad = update_data.id_estado_unidad
    if update_data.observaciones is not None:
        db_unidad.observaciones = update_data.observaciones
        
    db.commit()
    db.refresh(db_unidad)
    return db_unidad
    

def get_peliculas_activas(db: Session): # -- Obtiene todas las películas activas con sus relaciones para la página principal. 
    query = db.query(db_models.Pelicula).options(
        joinedload(db_models.Pelicula.genero),
        joinedload(db_models.Pelicula.director),
        joinedload(db_models.Pelicula.clasificacion),
        joinedload(db_models.Pelicula.idioma),
        joinedload(db_models.Pelicula.tipo_pelicula),
        joinedload(db_models.Pelicula.actores)
    ).filter(db_models.Pelicula.activo == True)
    
    peliculas = query.all()
    return peliculas


# --- Módulo 4: Consultar catálogo con filtros ---
@router.get("/", response_model=List[schemas.Pelicula])
def consultar_catalogo(
    genero_id: Optional[int] = Query(None, alias="genero"),
    ano: Optional[int] = Query(None),
    director_id: Optional[int] = Query(None, alias="director"),
    idioma_id: Optional[int] = Query(None, alias="idioma"),
    clasificacion_id: Optional[int] = Query(None, alias="clasificacion"),
    actor_id: Optional[int] = Query(None, alias="actor"), 
    db: Session = Depends(get_db)
):
    query = db.query(db_models.Pelicula).options(
        joinedload(db_models.Pelicula.genero),
        joinedload(db_models.Pelicula.director),
        joinedload(db_models.Pelicula.clasificacion),
        joinedload(db_models.Pelicula.idioma),
        joinedload(db_models.Pelicula.tipo_pelicula),
        joinedload(db_models.Pelicula.actores) 
    )
    
    # --- FILTRO DE BAJA LÓGICA ---
    # Esto es correcto
    query = query.filter(db_models.Pelicula.activo == True)
    
    # --- INICIO DE LA MODIFICACIÓN ---
    # Comprobamos explícitamente "is not None" en lugar de solo "if valor:"
    
    if genero_id is not None:
        query = query.filter(db_models.Pelicula.id_genero == genero_id)
    if ano is not None:
        query = query.filter(db_models.Pelicula.anio == ano)
    if director_id is not None:
        query = query.filter(db_models.Pelicula.id_director == director_id)
    if idioma_id is not None:
        query = query.filter(db_models.Pelicula.id_idioma == idioma_id)
    if clasificacion_id is not None:
        query = query.filter(db_models.Pelicula.id_clasificacion == clasificacion_id)
    if actor_id is not None:
        query = query.filter(db_models.Pelicula.actores.any(id_actor=actor_id))
    
    print("--- \nEJECUTANDO CONSULTA DE CATALOGO:")
    print(str(query))

    peliculas = query.all()
    return peliculas


# --- Módulo 5: Dar de baja una película (VERSIÓN CORREGIDA: BAJA LÓGICA) ---
@router.post("/{id_pelicula}/baja", status_code=200)
def dar_de_baja_pelicula_logica(
    id_pelicula: int,
    datos_baja: schemas.PeliculaBajaCreate,
    db: Session = Depends(get_db)
):
    db_pelicula = db.query(db_models.Pelicula).filter(
        db_models.Pelicula.id_pelicula == id_pelicula,
        db_models.Pelicula.activo == True
    ).first()
    
    if not db_pelicula:
        raise HTTPException(status_code=404, detail="Película activa no encontrada")
    
    # 1. Marcar la película como inactiva
    db_pelicula.activo = False
    
    # 2. Crear el registro en el log
    nuevo_log = db_models.LogBaja(
        id_pelicula=id_pelicula,
        fecha_baja=date.today(),
        motivo=datos_baja.motivo,
        usuario_responsable=datos_baja.usuario_responsable
    )
    db.add(nuevo_log)
    
    db.commit()
    
    return {"mensaje": f"Película ID {id_pelicula} ha sido dada de baja y registrada en el log."}