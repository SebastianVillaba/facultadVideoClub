document.addEventListener("DOMContentLoaded", function() {

    // --- Definición de Modales ---
    const modalInfoPelicula = document.getElementById("modal-info-pelicula");
    const btnCerrarModalInfo = document.querySelector(".close-info");
    const modalInfoContenido = document.getElementById("modal-info-contenido");
    const modalInfoTitulo = document.getElementById("modal-info-titulo");

    const modalFormPelicula = document.getElementById("modal-form-pelicula");
    const btnAbrirModalForm = document.getElementById("btn-agregar-pelicula");
    const btnCerrarModalForm = document.querySelector(".close-form");
    const modalFormTitulo = document.getElementById("modal-form-titulo");
    const formPelicula = document.getElementById("form-pelicula");

    const modalStock = document.getElementById("modal-stock");
    const btnCerrarModalStock = document.querySelector(".close-stock");
    const modalStockContenido = document.getElementById("modal-stock-contenido");
    const modalStockTitulo = document.getElementById("modal-stock-titulo");

    const modalBajaPelicula = document.getElementById("modal-baja-pelicula");
    const btnCerrarModalBaja = document.querySelector(".close-baja");
    const formBajaPelicula = document.getElementById("form-baja-pelicula");
    const modalBajaTitulo = document.getElementById("modal-baja-titulo");

    // Eliminar forms __usuarios-funcionarios__
    const deleteForms = document.querySelectorAll("form.delete-form");


    let currentStockPeliculaId = null;
    let catalogos = {}; // Variable global para guardar los catálogos
    
    // --- Lógica Filtro Principal (Buscador) ---
    const filtroPeliculas = document.getElementById("filtro-peliculas");
    const tablaPeliculas = document.getElementById("tabla-peliculas");
    if (filtroPeliculas && tablaPeliculas) {
        let tbody = tablaPeliculas.getElementsByTagName("tbody")[0];
        if (tbody) {
            filtroPeliculas.onkeyup = function() {
                const texto = filtroPeliculas.value.toLowerCase();
                const filas = tbody.getElementsByTagName("tr");
                for (let i = 0; i < filas.length; i++) {
                    let celdaTitulo = filas[i].getElementsByTagName("td")[1];
                    if (celdaTitulo) {
                        let titulo = celdaTitulo.textContent || celdaTitulo.innerText;
                        if (titulo.toLowerCase().indexOf(texto) > -1) {
                            filas[i].style.display = "";
                        } else {
                            filas[i].style.display = "none";
                        }
                    }
                }
            };
        }
    }

    // Confirmación de eliminación para formularios de eliminación
    deleteForms.forEach(form => {
        form.addEventListener("submit", (e) => {
            const confirmDelete = confirm("¿Está seguro que desea eliminar este funcionario?");
            if (!confirmDelete) {
                e.preventDefault(); // Cancelar envío si no confirma
            }
        });
    });

    // --- Lógica Modal 1: Ver Info ---
    const abrirModalInfo = async (id) => {
        if (!modalInfoPelicula) return;
        modalInfoPelicula.style.display = "block";
        if (modalInfoTitulo) modalInfoTitulo.textContent = "Cargando...";
        if (modalInfoContenido) modalInfoContenido.innerHTML = "<p>Obteniendo detalles...</p>";

        try {
            const response = await fetch(`/peliculas/${id}`);
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(`Error ${response.status}: ${errorData.detail || 'No se pudo cargar la película.'}`);
            }
            const pelicula = await response.json();
            
            if (modalInfoTitulo) modalInfoTitulo.textContent = pelicula.titulo;
            if (modalInfoContenido) {
                const portadaUrl = pelicula.portada_url || 'https://via.placeholder.com/300x450/1e1e1e/fff?text=N/A';
                const sinopsis = pelicula.trama || 'No hay sinopsis disponible.';
                const duracion = pelicula.duracion ? `${pelicula.duracion} min.` : 'N/A';
                
                let datosActores = "N/A";
                if (pelicula.actores && pelicula.actores.length > 0) {
                    datosActores = pelicula.actores.map(actor => actor.nombre_actor).join(', ');
                }

                modalInfoContenido.innerHTML = `
                    <div class="modal-info-portada">
                        <img src="${portadaUrl}" alt="Portada de ${pelicula.titulo}">
                    </div>
                    <div class="modal-info-detalles">
                        <p class="meta-data">
                            ${pelicula.genero.nombre_genero} / ${pelicula.anio} / ${duracion}
                        </p>
                        <h4>Sinopsis</h4>
                        <p>${sinopsis}</p>
                        <h4>Detalles</h4>
                        <p><strong>Director:</strong> ${pelicula.director.nombre_director}</p>
                        <p><strong>Actores:</strong> ${datosActores}</p>
                        <p><strong>Clasificación:</strong> ${pelicula.clasificacion.nombre_clasificacion}</p>
                        <p><strong>Idioma:</strong> ${pelicula.idioma.idioma} ${pelicula.subtitulos ? '(Subtitulada)' : ''}</p>
                        <p><strong>Tipo:</strong> ${pelicula.tipo_pelicula.tipo_pelicula}</p>
                        <h4>Inventario</h4>
                        <p><strong>Total en inventario:</strong> ${pelicula.unidades_totales || 0} copias</p>
                    </div>
                `;
            }
        } catch (error) {
            console.error("Error al cargar película:", error);
            if (modalInfoTitulo) modalInfoTitulo.textContent = "Error";
            if (modalInfoContenido) modalInfoContenido.innerHTML = `<p style="color: var(--color-error);">${error.message}</p>`;
        }
    };
    const cerrarModalInfo = () => { 
        if (modalInfoPelicula) modalInfoPelicula.style.display = "none"; 
        if (modalInfoContenido) modalInfoContenido.innerHTML = "";
    };
    if (btnCerrarModalInfo) { btnCerrarModalInfo.onclick = cerrarModalInfo; }


    // --- Lógica Modal 2: Formulario (Agregar/Editar) ---
    const abrirModalForm = () => { if (modalFormPelicula) modalFormPelicula.style.display = "block"; };
    const cerrarModalForm = () => { if (modalFormPelicula) modalFormPelicula.style.display = "none"; if (formPelicula) formPelicula.reset(); };

    // 1. Cargar todos los catálogos
    async function cargarCatalogos() {
        try {
            const [generos, directores, clasificaciones, idiomas, tipos, estados, actores] = await Promise.all([
                fetch('/catalogos/generos/').then(res => res.json()),
                fetch('/catalogos/directores/').then(res => res.json()),
                fetch('/catalogos/clasificaciones/').then(res => res.json()),
                fetch('/catalogos/idiomas/').then(res => res.json()),
                fetch('/catalogos/tipos_pelicula/').then(res => res.json()),
                fetch('/catalogos/estados_unidad/').then(res => res.json()),
                fetch('/catalogos/actores/').then(res => res.json())
            ]);
            
            catalogos = { generos, directores, clasificaciones, idiomas, tipos, estados, actores };

            popularDropdowns();
        } catch (error) {
            console.error("Error fatal al cargar catálogos:", error);
            alert("No se pudieron cargar los datos necesarios para el formulario. Recargue la página.");
        }
    }

    // 2. Función para poblar los <select>
    function popularDropdowns() {
        const popularSelect = (selectId, data, idField, nameField, opcionPorDefecto = "Seleccione...") => {
            const select = document.getElementById(selectId);
            if (!select) return;
            const valorSeleccionado = select.value;
            
            select.innerHTML = `<option value="">${opcionPorDefecto}</option>`; 
            data.forEach(item => {
                select.innerHTML += `<option value="${item[idField]}">${item[nameField]}</option>`;
            });
            if (valorSeleccionado) {
                select.value = valorSeleccionado;
            }
        };

        // Dropdowns del Modal de Formulario
        if (catalogos.generos) popularSelect('genero', catalogos.generos, 'id_genero', 'nombre_genero');
        if (catalogos.directores) popularSelect('director', catalogos.directores, 'id_director', 'nombre_director');
        if (catalogos.clasificaciones) popularSelect('clasificacion', catalogos.clasificaciones, 'id_clasificacion', 'nombre_clasificacion');
        if (catalogos.idiomas) popularSelect('idioma', catalogos.idiomas, 'id_idioma', 'idioma');
        if (catalogos.tipos) popularSelect('tipo_pelicula', catalogos.tipos, 'id_tipo_pelicula', 'tipo_pelicula');
        if (catalogos.actores) popularSelect('actores', catalogos.actores, 'id_actor', 'nombre_actor');

        // --- NUEVO: Popular los filtros de la tabla principal ---
        if (catalogos.generos) popularSelect('filtro-genero', catalogos.generos, 'id_genero', 'nombre_genero', 'Todos');
        if (catalogos.directores) popularSelect('filtro-director', catalogos.directores, 'id_director', 'nombre_director', 'Todos');
        if (catalogos.actores) popularSelect('filtro-actor', catalogos.actores, 'id_actor', 'nombre_actor', 'Todos');
        // --- FIN NUEVO ---
    }

    // 3. Abrir modal para "AGREGAR"
    if (btnAbrirModalForm) {
        btnAbrirModalForm.onclick = () => {
            formPelicula.reset();
            document.getElementById('pelicula-id').value = '';
            if (modalFormTitulo) modalFormTitulo.textContent = "Agregar Nueva Película";
            popularDropdowns(); // Asegura que los selects estén poblados
            abrirModalForm();
        };
    }
    if (btnCerrarModalForm) { btnCerrarModalForm.onclick = cerrarModalForm; }

    // 4. Abrir modal para "EDITAR"
    const abrirModalEditar = async (id) => {
        formPelicula.reset();
        document.getElementById('pelicula-id').value = '';
        if (modalFormTitulo) modalFormTitulo.textContent = "Cargando datos para editar...";
        abrirModalForm();
        
        try {
            // Aseguramos que los dropdowns estén listos
            if (!catalogos.generos) await cargarCatalogos();
            else popularDropdowns(); 

            const response = await fetch(`/peliculas/${id}`);
            if (!response.ok) throw new Error('No se pudieron cargar los datos de la película.');
            const pelicula = await response.json();

            if (modalFormTitulo) modalFormTitulo.textContent = "Editar: " + pelicula.titulo;
            
            document.getElementById('pelicula-id').value = pelicula.id_pelicula;
            document.getElementById('titulo').value = pelicula.titulo;
            document.getElementById('anio').value = pelicula.anio;
            document.getElementById('duracion').value = pelicula.duracion;
            document.getElementById('sinopsis').value = pelicula.trama;
            document.getElementById('portada-url').value = pelicula.portada_url;
            document.getElementById('subtitulos').value = pelicula.subtitulos;
            document.getElementById('genero').value = pelicula.genero.id_genero;
            document.getElementById('director').value = pelicula.director.id_director;
            document.getElementById('clasificacion').value = pelicula.clasificacion.id_clasificacion;
            document.getElementById('idioma').value = pelicula.idioma.id_idioma;
            document.getElementById('tipo_pelicula').value = pelicula.tipo_pelicula.id_tipo_pelicula;

            const selectActores = document.getElementById('actores');
            const idsActoresPeli = pelicula.actores.map(actor => actor.id_actor.toString());
            Array.from(selectActores.options).forEach(option => {
                option.selected = idsActoresPeli.includes(option.value);
            });

        } catch (error) {
            console.error("Error al cargar película para editar:", error);
            cerrarModalForm();
            alert("Error: " + error.message);
        }
    };

    // 5. Manejar el envío del formulario (Crear/Editar)
    if (formPelicula) {
        formPelicula.onsubmit = async (e) => {
            e.preventDefault();
            
            const id = document.getElementById('pelicula-id').value;
            const btnGuardar = document.getElementById('btn-guardar-form');
            btnGuardar.disabled = true;
            btnGuardar.textContent = "Guardando...";

            const idsActoresSeleccionados = Array.from(document.getElementById('actores').selectedOptions).map(opt => parseInt(opt.value, 10)) || null;

            const datosPelicul = {
                titulo: document.getElementById('titulo').value,
                anio: parseInt(document.getElementById('anio').value, 10) || null,
                duracion: parseInt(document.getElementById('duracion').value, 10) || null,
                trama: document.getElementById('sinopsis').value,
                portada_url: document.getElementById('portada-url').value,
                subtitulos: document.getElementById('subtitulos').value === 'true',
                id_genero: parseInt(document.getElementById('genero').value, 10),
                id_director: parseInt(document.getElementById('director').value, 10),
                id_clasificacion: parseInt(document.getElementById('clasificacion').value, 10),
                id_idioma: parseInt(document.getElementById('idioma').value, 10),
                id_tipo_pelicula: parseInt(document.getElementById('tipo_pelicula').value, 10),
                actores: idsActoresSeleccionados, 
                unidades_totales: 0 // Esto podría manejarse de otra forma, pero lo dejamos
            };

            const esActualizacion = id && id !== '';
            const method = esActualizacion ? 'PUT' : 'POST';
            const url = esActualizacion ? `/peliculas/${id}` : '/peliculas/';

            try {
                const response = await fetch(url, {
                    method: method,
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(datosPelicul)
                });

                if (!response.ok) {
                    const error = new Error("Error de la API");
                    error.response = response;
                    throw error;
                }

                cerrarModalForm();
                alert(esActualizacion ? 'Película actualizada con éxito' : 'Película creada con éxito');
                await cargarTablaPeliculas(); // --- NUEVO: Recargamos la tabla ---

            } catch (error) {
                console.error("Error al guardar película:", error);
                if (error.response && error.response.status === 422) {
                    const errorData = await error.response.json();
                    const primerError = errorData.detail[0];
                    alert(`Error de validación: El campo '${primerError.loc[1]}' ${primerError.msg}`);
                } else {
                    alert("Error al guardar: " + (error.message || "Error desconocido"));
                }
            } finally {
                btnGuardar.disabled = false;
                btnGuardar.textContent = "Guardar";
            }
        };
    }

    // --- Lógica Modal 3: Stock de Copias ---
    const abrirModalStock = (id, titulo) => {
        if (!modalStock) return;
        currentStockPeliculaId = id;
        if (modalStockTitulo) modalStockTitulo.textContent = "Inventario de: " + titulo;
        cargarCopiasDeStock(id);
        abrirModalStock(); // <-- Error aquí, debe ser modalStock.style.display = "block";
    };
    
    // CORRECCIÓN de la función anterior:
    const ABRIR_MODAL_STOCK_CORREGIDA = (id, titulo) => {
        if (!modalStock) return;
        currentStockPeliculaId = id;
        if (modalStockTitulo) modalStockTitulo.textContent = "Inventario de: " + titulo;
        modalStock.style.display = "block";
        cargarCopiasDeStock(id); // Cargar después de mostrar
    };
    
    const cerrarModalStock = () => { if (modalStock) modalStock.style.display = "none"; if (modalStockContenido) modalStockContenido.innerHTML = "<p>Cargando...</p>"; };
    if (btnCerrarModalStock) { btnCerrarModalStock.onclick = cerrarModalStock; }

    function mostrarCopiasFiltradas(copias, filtro) {
        const listaUL = document.getElementById("lista-de-copias");
        if (!listaUL) return; 

        let opcionesHtml = "";
        if (catalogos.estados) {
            opcionesHtml = catalogos.estados.map(estado => 
                `<option value="${estado.id_estado_unidad}">${estado.nombre_estado}</option>`
            ).join('');
        }

        let copiasFiltradas = copias;
        
        // --- CORRECCIÓN 2: Añadir 'c.estado &&' para un filtrado seguro ---
        if (filtro === 'disponible') {
            copiasFiltradas = copias.filter(c => c.estado && c.estado.nombre_estado === 'Disponible');
        } else if (filtro === 'alquilada') {
            copiasFiltradas = copias.filter(c => c.estado && c.estado.nombre_estado === 'Alquilada');
        }

        let html = "";
        if (copiasFiltradas.length > 0) {
            copiasFiltradas.sort((a, b) => a.id_unidad - b.id_unidad); 
            copiasFiltradas.forEach(copia => {
                const observaciones = copia.observaciones || 'Sin observaciones'; 
                html += `
                    <li>
                        <div>
                            <span class="copia-id">ID Unidad: ${copia.id_unidad}</span>
                            <span class="copia-lote">(${observaciones})</span>
                        </div>
                        <select class="copia-estado-select" data-unidad-id="${copia.id_unidad}">
                            ${opcionesHtml}
                        </select>
                    </li>
                `;
            });
        } else {
            html = "<li style='justify-content: center; color: var(--color-texto-secundario);'>No se encontraron copias con ese filtro.</li>";
        }
        
        listaUL.innerHTML = html;
        
        copiasFiltradas.forEach(copia => {
            const selectElement = listaUL.querySelector(`select[data-unidad-id="${copia.id_unidad}"]`);
            
            // --- CORRECCIÓN 3: Comprobar si 'copia.estado' existe antes de usarlo ---
            if (selectElement && copia.estado) {
                selectElement.value = copia.estado.id_estado_unidad;
                // Asignar clase de color al select
                const nombreEstado = (copia.estado.nombre_estado || '').toLowerCase();
                const claseEstado = ['disponible', 'alquilada', 'dañada', 'perdida'].includes(nombreEstado) ? `estado-${nombreEstado}` : '';
                selectElement.className = `copia-estado-select ${claseEstado}`;
                selectElement.onchange = handleEstadoChange;
            } else if (selectElement) {
                // Si la copia no tiene estado (es null), la mostramos como "estado-perdida" o gris.
                selectElement.value = ""; // Sin valor
                selectElement.className = 'copia-estado-select estado-perdida';
                selectElement.onchange = handleEstadoChange;
            }
        });

        document.querySelectorAll('.stock-filters .btn-filtro').forEach(btn => {
            btn.classList.remove('active');
        });
        document.getElementById(`filtro-${filtro}`).classList.add('active');
    }

    async function cargarCopiasDeStock(idPelicula) {
        // Poblar el dropdown de "Agregar Copia"
        const selectEstado = document.getElementById('select-estado-inicial');
            if (selectEstado && catalogos.estados) {
                selectEstado.innerHTML = '<option value="">Seleccione estado...</option>';
                let idDisponible = '1'; // Asumimos 1 como 'Disponible'
                catalogos.estados.forEach(estado => {
                    selectEstado.innerHTML += `<option value="${estado.id_estado_unidad}">${estado.nombre_estado}</option>`;
                    if (estado.nombre_estado === 'Disponible') idDisponible = estado.id_estado_unidad;
                });
                selectEstado.value = idDisponible;
            }

        try {
            // Limpiar contenido antes de cargar
            if (modalStockContenido) modalStockContenido.innerHTML = "<p>Cargando...</p>";
            
            const response = await fetch(`/peliculas/${idPelicula}/unidades/`);
            if (!response.ok) {
                throw new Error("No se pudo cargar el inventario.");
            }
            const copias = await response.json();
            
            if (copias.length > 0) {
                const total = copias.length;
                
                // --- CORRECCIÓN 1: Añadir 'c.estado &&' para un conteo seguro ---
                const disponibles = copias.filter(c => c.estado && c.estado.nombre_estado === 'Disponible').length;
                const alquiladas = copias.filter(c => c.estado && c.estado.nombre_estado === 'Alquilada').length;

                let html = `
                    <div class="stock-summary">
                        <div class="summary-item">
                            <h4>${total}</h4> <p>Total</p>
                        </div>
                        <div class="summary-item">
                            <h4 style="color: #28a745;">${disponibles}</h4> <p>Disponibles</p>
                        </div>
                        <div class="summary-item">
                            <h4 style="color: #dc3545;">${alquiladas}</h4> <p>Alquiladas</p>
                        </div>
                    </div>
                    <div class="stock-filters">
                        <button class="btn-filtro" id="filtro-total">Total (${total})</button>
                        <button class="btn-filtro" id="filtro-disponible">Disponibles (${disponibles})</button>
                        <button class="btn-filtro" id="filtro-alquilada">Alquiladas (${alquiladas})</button>
                    </div>
                    <ul id="lista-de-copias"></ul> `;
                
                if (modalStockContenido) modalStockContenido.innerHTML = html;
                
                document.getElementById('filtro-total').onclick = () => mostrarCopiasFiltradas(copias, 'total');
                document.getElementById('filtro-disponible').onclick = () => mostrarCopiasFiltradas(copias, 'disponible');
                document.getElementById('filtro-alquilada').onclick = () => mostrarCopiasFiltradas(copias, 'alquilada');

                mostrarCopiasFiltradas(copias, 'total');
                
            } else {
                if (modalStockContenido) modalStockContenido.innerHTML = "<p style='text-align: center; color: var(--color-texto-secundario); padding: 20px;'>No se encontraron copias físicas registradas para esta película.</p>";
            }
        } catch (error) {
            console.error("Error al cargar inventario:", error);
            if (modalStockContenido) modalStockContenido.innerHTML = `<p style="color: var(--color-error);">${error.message}</p>`;
        }
    }
    // --- Fin Lógica Modal 3 ---

    // --- Lógica de Baja Lógica (Módulo 9) ---
    const abrirModalBaja = (id, titulo) => {
        if (!modalBajaPelicula) return;
        document.getElementById('baja-pelicula-id').value = id;
        modalBajaTitulo.textContent = `Dar de Baja: ${titulo}`;
        modalBajaPelicula.style.display = "block";
    };
    const cerrarModalBaja = () => { if (modalBajaPelicula) modalBajaPelicula.style.display = "none"; if (formBajaPelicula) formBajaPelicula.reset(); };

    if (formBajaPelicula) {
        formBajaPelicula.onsubmit = async (e) => {
            e.preventDefault();
            
            const id = document.getElementById('baja-pelicula-id').value;
            const datosBaja = {
                usuario_responsable: document.getElementById('baja-usuario').value,
                motivo: document.getElementById('baja-motivo').value
            };
            
            const btn = formBajaPelicula.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = "Procesando...";

            try {
                const response = await fetch(`/peliculas/${id}/baja`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(datosBaja)
                });

                const data = await response.json(); 
                if (!response.ok) {
                    throw new Error(data.detail || data.mensaje || "Error desconocido.");
                }

                alert(data.mensaje);
                cerrarModalBaja();
                await cargarTablaPeliculas(); // --- NUEVO: Recargamos la tabla ---

            } catch (error) {
                console.error("Error al dar de baja:", error);
                alert("Error: " + error.message);
            } finally {
                btn.disabled = false;
                btn.textContent = "Confirmar Baja";
            }
        };
    }
    if (btnCerrarModalBaja) { btnCerrarModalBaja.onclick = cerrarModalBaja; }
    // --- FIN MÓDULO 9 ---

    // --- MÓDULO 6: AÑADIR NUEVA COPIA (UNIDAD) ---
    const formAgregarCopia = document.getElementById("form-agregar-copia");
    if (formAgregarCopia) {
        formAgregarCopia.onsubmit = async (e) => {
            e.preventDefault();
            
            if (!currentStockPeliculaId) {
                alert("Error: No se ha seleccionado ninguna película.");
                return;
            }

            const btn = formAgregarCopia.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = "Agregando...";

            const datosUnidad = {
                id_pelicula: parseInt(currentStockPeliculaId, 10),
                id_estado_unidad: parseInt(document.getElementById('select-estado-inicial').value, 10),
                observaciones: document.getElementById('input-observaciones').value || null
            };

            if (!datosUnidad.id_estado_unidad) {
                alert("Por favor, seleccione un estado inicial.");
                btn.disabled = false;
                btn.textContent = "Agregar Copia";
                return;
            }

            try {
                // Corrección: La ruta es /peliculas/unidades/
                const response = await fetch('/peliculas/unidades/', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(datosUnidad)
                });

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || "No se pudo agregar la copia.");
                }

                alert("Copia agregada exitosamente.");
                formAgregarCopia.reset();
                // Recargamos solo la lista de copias, no toda la página
                await cargarCopiasDeStock(currentStockPeliculaId);

            } catch (error) {
                alert("Error: " + error.message);
            } finally {
                btn.disabled = false;
                btn.textContent = "Agregar Copia";
            }
        };
    }
    // --- FIN MÓDULO 6 ---

    // --- MÓDULO 7: ACTUALIZAR ESTADO DE UNA COPIA ---
    async function handleEstadoChange(event) {
        const select = event.target;
        const unidadId = select.getAttribute('data-unidad-id');
        const nuevoEstadoId = select.value;
        const nuevoEstadoNombre = select.options[select.selectedIndex].text;
        
        if (!confirm(`¿Estás seguro de cambiar la unidad ID ${unidadId} al estado "${nuevoEstadoNombre}"?`)) {
            // Si cancela, recargamos el stock para revertir el <select>
            await cargarCopiasDeStock(currentStockPeliculaId);
            return;
        }

        const datosUpdate = {
            id_estado_unidad: parseInt(nuevoEstadoId, 10)
        };

        try {
            // Corrección: La ruta es /peliculas/unidades/{id}/estado
            const response = await fetch(`/peliculas/unidades/${unidadId}/estado`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(datosUpdate)
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || "No se pudo actualizar el estado.");
            }

            alert("Estado actualizado correctamente.");
            // Recargamos el stock para reflejar el cambio (y el nuevo color)
            await cargarCopiasDeStock(currentStockPeliculaId);

        } catch (error) {
            alert("Error: " + error.message);
            await cargarCopiasDeStock(currentStockPeliculaId); // Revertir en caso de error
        }
    }
    // --- FIN MÓDULO 7 ---


    // --- NUEVO: LÓGICA DE FILTROS Y RECARGA DE TABLA ---

    /**
     * Crea el HTML para una fila (<tr>) de película.
     */
    function crearFilaPelicula(pelicula) {
        const portadaUrl = pelicula.portada_url || 'https://via.placeholder.com/40x60/1e1e1e/fff?text=N/A';
        const genero = pelicula.genero ? pelicula.genero.nombre_genero : 'N/A';
        const anio = pelicula.anio || 'N/A';

        // Usamos comillas invertidas (backticks) para un string multi-línea
        return `
            <tr data-movie-id="${pelicula.id_pelicula}" data-movie-title="${pelicula.titulo}">
                <td>
                    <img src="${portadaUrl}" alt="cover" class="cover-img">
                </td>
                <td>${pelicula.titulo}</td>
                <td>${genero}</td>
                <td>${anio}</td>
                <td>
                    <button class="btn btn-icon btn-info btn-ver-info" title="Ver Info Completa">
                        <i class="fas fa-info-circle"></i>
                    </button>
                    <button class="btn btn-icon btn-stock btn-ver-stock" title="Ver Inventario (Stock)">
                        <i class="fas fa-barcode"></i>
                    </button>
                    <button class="btn btn-icon btn-edit" title="Editar Información">
                        <i class="fas fa-pencil"></i> </button>
                    <button class="btn btn-icon btn-delete" title="Dar de Baja Película">
                        <i class="fas fa-trash-can"></i> </button>
                </td>
            </tr>
        `;
    }

    /**
     * Vuelve a asignar los listeners a los botones de la tabla (Info, Stock, Edit, Delete).
     * Debe llamarse CADA VEZ que se redibuja la tabla.
     */
    function attachTableEventListeners() {
        const btnsVerInfo = document.querySelectorAll(".btn-ver-info");
        const btnsVerStock = document.querySelectorAll(".btn-ver-stock");
        const btnsEditarPelicula = document.querySelectorAll(".btn-edit");
        const btnsEliminarPelicula = document.querySelectorAll(".btn-delete");

        btnsVerInfo.forEach(btn => {
            btn.onclick = () => {
                const id = btn.closest('tr').getAttribute('data-movie-id');
                abrirModalInfo(id);
            };
        });

        btnsVerStock.forEach(btn => {
            btn.onclick = () => {
                const fila = btn.closest('tr');
                const id = fila.getAttribute('data-movie-id');
                const titulo = fila.getAttribute('data-movie-title');
                ABRIR_MODAL_STOCK_CORREGIDA(id, titulo); // Usamos la función corregida
            };
        });

        btnsEditarPelicula.forEach(btn => {
            btn.onclick = () => {
                const id = btn.closest('tr').getAttribute('data-movie-id');
                abrirModalEditar(id);
            };
        });

        btnsEliminarPelicula.forEach(btn => {
            btn.onclick = () => {
                const fila = btn.closest('tr');
                const id = fila.getAttribute('data-movie-id');
                const titulo = fila.getAttribute('data-movie-title');
                abrirModalBaja(id, titulo);
            };
        });
    }

    /**
     * Función principal para cargar/recargar la tabla de películas desde la API.
     * Acepta parámetros de consulta (ej: "genero=1&ano=2023").
     */
    async function cargarTablaPeliculas(queryParams = "") {
        const tbody = document.getElementById("tabla-peliculas")?.getElementsByTagName("tbody")[0];
        if (!tbody) return;

        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center;">Cargando películas...</td></tr>';
        
        try {
            const response = await fetch(`/peliculas/?${queryParams}`);
            if (!response.ok) {
                throw new Error("No se pudo cargar el catálogo.");
            }
            const peliculas = await response.json();

            tbody.innerHTML = ""; // Limpiar "Cargando..."

            if (peliculas.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: var(--color-texto-secundario);">No se encontraron películas con esos filtros.</td></tr>';
                return;
            }

            peliculas.forEach(pelicula => {
                tbody.innerHTML += crearFilaPelicula(pelicula);
            });

            // Volver a asignar todos los listeners a los nuevos botones
            attachTableEventListeners();

        } catch (error) {
            console.error("Error al cargar la tabla:", error);
            tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--color-error);">${error.message}</td></tr>`;
        }
    }

    // --- FIN NUEVO ---


    // --- Lógica Global de Cierre de Modales ---
    window.onclick = function(event) {
        if (event.target == modalInfoPelicula) { cerrarModalInfo(); }
        if (event.target == modalFormPelicula) { cerrarModalForm(); }
        if (event.target == modalStock) { cerrarModalStock(); }
        if (event.target == modalBajaPelicula) { cerrarModalBaja(); }
    };

    // --- INICIALIZACIÓN DE LA PÁGINA ---

    // 1. Cargar los catálogos para todos los dropdowns (filtros y modales)
    cargarCatalogos();

    // 2. Asignar listeners a los botones de la tabla cargada inicialmente por Jinja2
    attachTableEventListeners();

    // --- NUEVO: Listeners para los botones de filtro ---
    const btnFiltrar = document.getElementById("btn-filtrar");
    const btnLimpiarFiltros = document.getElementById("btn-limpiar-filtros");

    if (btnFiltrar) {
        btnFiltrar.onclick = () => {
            // Construir los parámetros de consulta
            const params = new URLSearchParams();
            
            const genero = document.getElementById('filtro-genero').value;
            const director = document.getElementById('filtro-director').value;
            const actor = document.getElementById('filtro-actor').value;
            const ano = document.getElementById('filtro-ano').value;

            if (genero) params.append('genero', genero);
            if (director) params.append('director', director);
            if (actor) params.append('actor', actor);
            if (ano) params.append('ano', ano);
            
            // Recargar la tabla con los filtros
            cargarTablaPeliculas(params.toString());
        };
    }

    if (btnLimpiarFiltros) {
        btnLimpiarFiltros.onclick = () => {
            // Limpiar los campos del formulario de filtro
            document.getElementById('filtro-genero').value = "";
            document.getElementById('filtro-director').value = "";
            document.getElementById('filtro-actor').value = "";
            document.getElementById('filtro-ano').value = "";
            
            // Recargar la tabla sin filtros
            cargarTablaPeliculas("");
        };
    }
    
    function sortTableByColumn(table, colIndex, sortType = 'string') {
        const tbody = table.tBodies[0];
        let rows = Array.from(tbody.querySelectorAll("tr"));
        let asc = table.querySelectorAll("th")[colIndex].dataset.sortDir !== 'asc'; // Invertir dirección

        // Actualizar la dirección de orden en el atributo
        table.querySelectorAll("th").forEach(th => th.dataset.sortDir = '');
        table.querySelectorAll("th")[colIndex].dataset.sortDir = asc ? 'asc' : 'desc';

        rows.sort((rowA, rowB) => {
            let valA = rowA.cells[colIndex].textContent.trim().toLowerCase();
            let valB = rowB.cells[colIndex].textContent.trim().toLowerCase();

            if (sortType === 'number') {
                valA = parseFloat(valA) || 0;
                valB = parseFloat(valB) || 0;
            }

            if (valA < valB) {
                return asc ? -1 : 1;
            }
            if (valA > valB) {
                return asc ? 1 : -1;
            }
            return 0;
        });

        // Re-añadir las filas ordenadas
        rows.forEach(row => tbody.appendChild(row));
    }

    // Asignar los listeners a las cabeceras ordenables
    document.querySelectorAll("#tabla-peliculas th.sortable").forEach(header => {
        header.addEventListener("click", () => {
            const table = header.closest("table");
            const colIndex = header.getAttribute("data-sort-col");
            const sortType = header.getAttribute("data-sort-type") || 'string';
            sortTableByColumn(table, colIndex, sortType);
        });
    });
});