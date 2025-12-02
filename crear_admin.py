from database import get_db, SessionLocal
from auth import hash_password
from models import Usuario

db = SessionLocal()

# Crear un usuario admin básico
nombre = "admin"
password = "1234"
hash_pass = hash_password(password)

nuevo_usuario = Usuario(
    NOMBRE_USUARIO=nombre,
    CONTRASENA_USUARIO=hash_pass,
    ID_ROL=1  # Asegúrate que el rol 1 existe en la tabla rol_usuario
)

db.add(nuevo_usuario)
db.commit()
print(f"✅ Usuario '{nombre}' creado con contraseña '{password}' (hash guardado correctamente).")
db.close()
