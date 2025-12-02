document.addEventListener("DOMContentLoaded", function() {

    // --- Lógica de Pestañas (Tabs) ---
    const tabButtons = document.querySelectorAll(".tab-btn");
    const tabContents = document.querySelectorAll(".tab-content");

    tabButtons.forEach(button => {
        button.addEventListener("click", () => {
            // Quitar 'active' de todos los botones y contenidos
            tabButtons.forEach(btn => btn.classList.remove("active"));
            tabContents.forEach(content => content.classList.remove("active"));

            // Añadir 'active' al botón y contenido clickeado
            const tabId = button.getAttribute("data-tab");
            button.classList.add("active");
            document.getElementById(tabId).classList.add("active");
        });
    });

    // --- Lógica de CREAR (POST) ---
    const addForms = document.querySelectorAll("form[id^='form-add-']");
    addForms.forEach(form => {
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            
            const endpoint = form.getAttribute("data-endpoint");
            const fieldName = form.getAttribute("data-field");
            const input = form.querySelector(".catalogo-input");
            const name = input.value;
            const btn = form.querySelector("button[type='submit']");
            
            const bodyData = {};
            bodyData[fieldName] = name;

            btn.disabled = true;
            btn.textContent = "Guardando...";

            try {
                const response = await fetch(endpoint, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(bodyData)
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || "Error al crear el ítem.");
                }

                alert("¡Creado exitosamente!");
                location.reload(); // Recargamos la página para ver el nuevo ítem

            } catch (error) {
                alert("Error: " + error.message);
                btn.disabled = false;
                btn.textContent = "Añadir";
            }
        });
    });

    // --- Lógica de ELIMINAR (DELETE) ---
    const deleteButtons = document.querySelectorAll(".btn-delete");
    deleteButtons.forEach(button => {
        button.addEventListener("click", async (e) => {
            const id = button.getAttribute("data-id");
            const name = button.getAttribute("data-name");
            const endpoint = button.getAttribute("data-endpoint");

            if (!confirm(`¿Estás seguro de que deseas eliminar a "${name}" (ID: ${id})?\n\n¡Esta acción no se puede deshacer!`)) {
                return;
            }

            try {
                const response = await fetch(endpoint + id, {
                    method: 'DELETE'
                });

                if (!response.ok) {
                    const error = await response.json();
                    // Mostramos el error de "IntegrityError" que programamos en la API
                    throw new Error(error.detail || "No se pudo eliminar.");
                }

                alert(`"${name}" fue eliminado exitosamente.`);
                location.reload(); // Recargamos la página

            } catch (error) {
                alert("Error: " + error.message);
            }
        });
    });

    // --- Lógica de EDITAR (PUT) ---
    const modal = document.getElementById("modal-edit-catalogo");
    const modalForm = document.getElementById("form-edit-catalogo");
    const modalTitle = document.getElementById("modal-edit-titulo");
    const modalCloseBtn = document.getElementById("close-modal-edit");
    const editNameInput = document.getElementById("edit-name");
    const editIdInput = document.getElementById("edit-id");
    const editEndpointInput = document.getElementById("edit-endpoint");
    const editFieldNameInput = document.getElementById("edit-field-name");

    const editButtons = document.querySelectorAll(".btn-edit");

    // 1. Abrir el modal y cargar datos
    editButtons.forEach(button => {
        button.addEventListener("click", () => {
            const id = button.getAttribute("data-id");
            const name = button.getAttribute("data-name");
            const endpoint = button.getAttribute("data-endpoint");
            
            // Descubrir el nombre del campo (ej: 'nombre_genero') buscando en el form de "Añadir" de la misma pestaña
            const tabPane = button.closest('.tab-content');
            const addForm = tabPane.querySelector("form[id^='form-add-']");
            const fieldName = addForm.getAttribute("data-field");

            modalTitle.textContent = `Editar: ${name}`;
            editIdInput.value = id;
            editEndpointInput.value = endpoint;
            editNameInput.value = name;
            editFieldNameInput.value = fieldName; // Guardamos el nombre del campo (ej. "nombre_genero")
            
            modal.style.display = "block";
        });
    });

    // 2. Cerrar el modal
    const closeModal = () => {
        modal.style.display = "none";
        modalForm.reset();
    };
    modalCloseBtn.onclick = closeModal;
    window.onclick = (event) => {
        if (event.target == modal) {
            closeModal();
        }
    };

    // 3. Guardar cambios (PUT)
    modalForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const id = editIdInput.value;
        const endpoint = editEndpointInput.value;
        const newName = editNameInput.value;
        const fieldName = editFieldNameInput.value; // Recuperamos el nombre del campo
        const btn = document.getElementById("btn-guardar-edit");

        const bodyData = {};
        bodyData[fieldName] = newName; // Ej: { "nombre_genero": "Ciencia Ficción" }

        btn.disabled = true;
        btn.textContent = "Guardando...";

        try {
            const response = await fetch(endpoint + id, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(bodyData)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || "Error al actualizar.");
            }

            alert("¡Actualizado exitosamente!");
            closeModal();
            location.reload(); // Recargamos para ver los cambios

        } catch (error) {
            alert("Error: " + error.message);
            btn.disabled = false;
            btn.textContent = "Guardar Cambios";
        }
    });
});