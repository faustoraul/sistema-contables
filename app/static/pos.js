document.addEventListener('DOMContentLoaded', function() {
    var buscador = document.getElementById('buscador');
    var resultadosDiv = document.getElementById('resultados-busqueda');
    var carritoLista = document.getElementById('carrito-lista');
    var totalSpan = document.getElementById('total-venta');
    var btnCobrar = document.getElementById('btn-cobrar');
    
    var carrito = [];

    // 1. LÓGICA DE BÚSQUEDA
    if (buscador) {
        buscador.addEventListener('input', function() {
            var q = this.value.trim();
            if (q.length < 2) {
                resultadosDiv.innerHTML = '';
                return;
            }
            
            fetch('/pos/api/buscar?q=' + encodeURIComponent(q))
                .then(function(res) { return res.json(); })
                .then(function(data) {
                    resultadosDiv.innerHTML = '';
                    
                    if (data.length === 0) {
                        resultadosDiv.innerHTML = '<div class="list-group-item bg-dark text-secondary">No hay resultados.</div>';
                        return;
                    }
                    
                    data.forEach(function(p) {
                        var btn = document.createElement('button');
                        btn.type = 'button';
                        btn.className = 'list-group-item list-group-item-action bg-dark text-light border-secondary d-flex justify-content-between align-items-center';
                        
                        var htmlContent = '<div><strong>' + p.sku + '</strong> - ' + p.nombre + '<br>';
                        htmlContent += '<small class="text-info">Stock: ' + p.existencia + '</small></div>';
                        htmlContent += '<span class="badge bg-primary rounded-pill fs-6">RD$ ' + p.precio.toFixed(2) + '</span>';
                        
                        btn.innerHTML = htmlContent;
                        
                        // Al hacer clic, agregar al carrito
                        btn.onclick = function() { agregarAlCarrito(p); };
                        resultadosDiv.appendChild(btn);
                    });
                })
                .catch(function(err) {
                    console.error(err);
                    resultadosDiv.innerHTML = '<div class="list-group-item bg-danger text-white">Error de red al buscar.</div>';
                });
        });
    }

    // 2. FUNCIÓN AGREGAR AL CARRITO
    function agregarAlCarrito(prod) {
        var existente = null;
        for (var i = 0; i < carrito.length; i++) {
            if (carrito[i].id === prod.id) {
                existente = carrito[i];
                break;
            }
        }
        
        if (existente) {
            existente.cantidad += 1;
        } else {
            carrito.push({ 
                id: prod.id, 
                sku: prod.sku, 
                nombre: prod.nombre, 
                precio: prod.precio, 
                cantidad: 1, 
                descuento: 0 
            });
        }
        
        buscador.value = '';
        resultadosDiv.innerHTML = '';
        buscador.focus();
        renderizarCarrito();
    }

    // 3. FUNCIÓN DIBUJAR EL CARRITO
    function renderizarCarrito() {
        carritoLista.innerHTML = '';
        var total = 0;
        
        for (var i = 0; i < carrito.length; i++) {
            var item = carrito[i];
            var subtotal = item.precio * item.cantidad;
            total += subtotal;
            
            var li = document.createElement('li');
            li.className = 'list-group-item bg-black text-light border-secondary d-flex justify-content-between align-items-center p-2';
            
            var htmlContent = '<div class="w-100">';
            htmlContent += '<div class="fw-bold text-truncate" style="max-width: 200px;">' + item.nombre + '</div>';
            htmlContent += '<div class="d-flex justify-content-between align-items-center mt-1">';
            
            // Botones de cantidad
            htmlContent += '<div class="input-group input-group-sm" style="width: 110px;">';
            htmlContent += '<button class="btn btn-outline-secondary" type="button" onclick="cambiarCant(' + i + ', -1)">-</button>';
            htmlContent += '<input type="text" class="form-control text-center bg-dark text-light" value="' + item.cantidad + '" readonly>';
            htmlContent += '<button class="btn btn-outline-secondary" type="button" onclick="cambiarCant(' + i + ', 1)">+</button>';
            htmlContent += '</div>';
            
            // Precio y botón eliminar
            htmlContent += '<div class="text-end">';
            htmlContent += '<div class="fw-bold text-success">RD$ ' + subtotal.toFixed(2) + '</div>';
            htmlContent += '<button type="button" class="btn btn-sm btn-outline-danger mt-1 px-2 py-0" onclick="eliminarDelCarrito(' + i + ')">X</button>';
            htmlContent += '</div>';
            
            htmlContent += '</div></div>';
            
            li.innerHTML = htmlContent;
            carritoLista.appendChild(li);
        }

        totalSpan.innerText = 'RD$ ' + total.toFixed(2);
    }

    // 4. FUNCIONES GLOBALES PARA LOS BOTONES + Y -
    window.cambiarCant = function(index, delta) {
        carrito[index].cantidad += delta;
        if (carrito[index].cantidad <= 0) {
            carrito.splice(index, 1);
        }
        renderizarCarrito();
    };

    window.eliminarDelCarrito = function(index) {
        carrito.splice(index, 1);
        renderizarCarrito();
    };

    // 5. LÓGICA DEL BOTÓN COBRAR (CON CSRF EXIMIDO)
    if (btnCobrar) {
        btnCobrar.addEventListener('click', function() {
            if (carrito.length === 0) {
                alert("El carrito está vacío.");
                return;
            }

            btnCobrar.disabled = true;
            btnCobrar.innerText = "Procesando...";

            var clienteId = document.getElementById('cliente-select').value;
            var csrfToken = document.getElementById('csrf_token').value;

            var payload = {
                cliente_id: clienteId,
                carrito: carrito
            };

            fetch('/pos/cobrar', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify(payload)
            })
            .then(function(res) {
                return res.json().then(function(data) {
                    if (data.success === true && data.redirect) {
                        window.location.href = data.redirect;
                    } else {
                        alert("Error del servidor: " + (data.error || "Desconocido"));
                        btnCobrar.disabled = false;
                        btnCobrar.innerText = "COBRAR";
                    }
                });
            })
            .catch(function(err) {
                console.error("Error de red:", err);
                alert("Error de conexión con el servidor.");
                btnCobrar.disabled = false;
                btnCobrar.innerText = "COBRAR";
            });
        });
    }
});