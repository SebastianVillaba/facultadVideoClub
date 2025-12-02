document.addEventListener("DOMContentLoaded", function() {

    const formParametro = document.getElementById("form-parametro");
    const btnGuardar = document.getElementById("btn-guardar-parametro");
    const tbody = document.getElementById("tbody-parametros");

    if (formParametro) {
        formParametro.onsubmit = async function(e) {
            e.preventDefault();
            
            btnGuardar.disabled = true;
            btnGuardar.textContent = "Guardando...";

            // Recolectar datos del formulario
            const datosParametro = {
                tipo_pelicula: document.getElementById("tipo_pelicula").value,
                precio_dia: parseFloat(document.getElementById("precio_dia").value),
                tiempo_prestamo: parseInt(document.getElementById("tiempo_prestamo").value),
                multa_retraso: parseFloat(document.getElementById("multa_retraso").value) || null,
                multa_danio: parseFloat(document.getElementById("multa_danio").value) || null
            };

            try {
                // Usamos el endpoint de la API que ya existía
                const response = await fetch('/catalogos/tipos_pelicula/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(datosParametro)
                });

                if (!response.ok) {
                    const errorData = await response.json();
                    if (response.status === 422) {
                        // Error de validación de FastAPI
                        const primerError = errorData.detail[0];
                        throw new Error(`Error de validación: El campo '${primerError.loc[1]}' ${primerError.msg}`);
                    }
                    throw new Error(errorData.detail || "No se pudo guardar el parámetro.");
                }

                const nuevoParametro = await response.json();

                // Si se guarda con éxito:
                alert("Parámetro guardado exitosamente.");
                formParametro.reset();
                
                // Añadir la nueva fila a la tabla dinámicamente
                const nuevaFila = `
                    <tr>
                        <td>${nuevoParametro.tipo_pelicula}</td>
                        <td>${nuevoParametro.precio_dia || 'N/A'}</td>
                        <td>${nuevoParametro.tiempo_prestamo || 'N/A'} días</td>
                        <td>${nuevoParametro.multa_retraso || 'N/A'}</td>
                        <td>${nuevoParametro.multa_danio || 'N/M'}</td>
                    </tr>
                `;
                tbody.innerHTML += nuevaFila; // Agregamos al final

            } catch (error) {
                console.error("Error al guardar:", error);
                alert("Error: " + error.message);
            } finally {
                btnGuardar.disabled = false;
                btnGuardar.textContent = "Guardar Parámetro";
            }
        };
    }
});