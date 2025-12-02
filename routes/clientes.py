from fastapi import APIRouter, Depends, Request, Form, status, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import date

from database import get_db
from database import templates
import models # Importamos todos los modelos

# --- IMPORTANTE ---
# Definimos el router
router = APIRouter(
    prefix="/cliente",  # Todas las rutas aquí empezarán con /cliente
    tags=["Clientes"]   # Para la documentación de la API
)

# 1. Página principal: lista de clientes
@router.get("/conseguir")
def home(request: Request, db: Session = Depends(get_db)):
    # Usamos el modelo 'models.Cliente'
    clientes = db.query(models.Cliente).order_by(models.Cliente.ID_CLIENTE.desc()).all()
    return templates.TemplateResponse("clientes.html", {
        "request": request,
        "clientes": clientes,
    })

# 2. Registrar nuevo cliente (CON CORRECCIONES)
@router.post("/registro")
def crear_cliente(
    nombre: str = Form(...),
    apellido: str = Form(...),
    direccion: str = Form(None),
    telefono: str = Form(...),
    email: str = Form(None),     
    activo: str = Form(...),      
    db: Session = Depends(get_db),
):
    # Convertir el valor del checkbox a Booleano
    cliente_esta_activo = (activo == "on")

    nuevo = models.Cliente(
        NOMBRE=nombre.strip(),
        APELLIDO=apellido.strip(),
        DIRECCION=direccion.strip() if direccion else None,
        TELEFONO=telefono.strip(),
        EMAIL=email.strip() if email else None, 
        FECHA_ALTA=date.today(),
        ACTIVO=cliente_esta_activo              
    )
    db.add(nuevo)
    db.commit()
    return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)


# 3. Eliminar cliente
@router.post("/{id}/borrar")
def borrar_cliente(id: int, db: Session = Depends(get_db)):
    cliente = db.get(models.Cliente, id)
    if cliente:
        db.delete(cliente)
        db.commit()
    return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)


# 4. Detalles del cliente con usuarios vinculados
@router.get("/{id}/detalles")
def detalles_cliente(id: int, request: Request, db: Session = Depends(get_db)):
    cliente = db.get(models.Cliente, id)
    if not cliente:
        return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)
    
    # Usamos el modelo 'models.UsuarioVinculado'
    vinculados = db.query(models.UsuarioVinculado).filter(models.UsuarioVinculado.ID_CLIENTE == id).all()
    
    return templates.TemplateResponse("detalles.html", {
        "request": request,
        "cliente": cliente,
        "vinculados": vinculados,
    })


# 5. Agregar usuario vinculado
@router.post("/{id}/vinculado/agregar")
def agregar_vinculado(
    id: int,
    nombre: str = Form(...),
    apellido: str = Form(...),
    parentesco: str = Form(...),
    db: Session = Depends(get_db),
):
    cliente = db.get(models.Cliente, id)
    if not cliente:
        return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)
    
    nuevo_vinculado = models.UsuarioVinculado(
        NOMBRE=nombre.strip(),
        APELLIDO=apellido.strip(),
        PARENTESCO=parentesco.strip(),
        ID_CLIENTE=id,
    )
    db.add(nuevo_vinculado)
    db.commit()
    return RedirectResponse(url=f"/cliente/{id}/detalles", status_code=status.HTTP_303_SEE_OTHER)


# 6. Eliminar usuario vinculado
@router.post("/{id}/vinculado/{vinculo_id}/borrar")
def borrar_vinculado(id: int, vinculo_id: int, db: Session = Depends(get_db)):
    vinculado = db.get(models.UsuarioVinculado, vinculo_id)
    if vinculado and vinculado.ID_CLIENTE == id:
        db.delete(vinculado)
        db.commit()
    return RedirectResponse(url=f"/cliente/{id}/detalles", status_code=status.HTTP_303_SEE_OTHER)


# 7. Editar cliente - mostrar formulario
@router.get("/{id}/editar")
def editar_cliente_form(id: int, request: Request, db: Session = Depends(get_db)):
    cliente = db.get(models.Cliente, id)
    if not cliente:
        return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)
    
    return templates.TemplateResponse("editar.html", {
        "request": request,
        "cliente": cliente,
    })


# 8. Editar cliente - procesar formulario (CON CORRECCIONES)
@router.post("/{id}/editar")
def editar_cliente(
    id: int,
    nombre: str = Form(...),
    apellido: str = Form(...),
    direccion: str = Form(None),
    telefono: str = Form(...),
    email: str = Form(None),      # <-- CAMPO NUEVO AÑADIDO
    activo: str = Form(...),      # <-- CAMPO CORREGIDO (recibe "on" u "off")
    db: Session = Depends(get_db),
):
    cliente = db.get(models.Cliente, id)
    if not cliente:
        return RedirectResponse(url="/cliente/conseguir", status_code=status.HTTP_303_SEE_OTHER)
    
    cliente.NOMBRE = nombre.strip()
    cliente.APELLIDO = apellido.strip()
    cliente.DIRECCION = direccion.strip() if direccion else None
    cliente.TELEFONO = telefono.strip()
    cliente.EMAIL = email.strip() if email else None  # <-- CAMPO NUEVO AÑADIDO
    cliente.ACTIVO = (activo == "on")               # <-- CAMPO CORREGIDO
    
    db.commit()
    return RedirectResponse(url=f"/cliente/{id}/detalles", status_code=status.HTTP_303_SEE_OTHER)
