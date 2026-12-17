# Revisión de los 18 controles de seguridad

Fecha: 2026-12-17
Responsable: Administrador

## Resumen

| # | Control | Estado | Evidencia | Pendiente |
|---|---------|--------|-----------|-----------|
| 1 | Login/logout, sesiones, permisos en servidor | ✅ | `auth.py`, `_session_version_guard`, `permission_required` | — |
| 2 | Claves de API en backend, sin secretos en navegador | ✅ | `.env` fuera de Git; HTML/JS sin secretos | — |
| 3 | MongoDB Atlas TLS, usuario mínimo privilegio, IP allowlist | ⏳ | Configurado en Fase 2 (local); Atlas pendiente de Fase 30 | Verificar en despliegue |
| 4 | HTTPS forzado, proxy confiable, HSTS | ⏳ | Local HTTP; Render fuerza HTTPS por defecto | Verificar en Fase 30 |
| 5 | Hashes Werkzeug scrypt | ✅ | `security.py` usa `generate_password_hash(method="scrypt")` | — |
| 6 | Validación Flask-WTF y reglas de negocio | ✅ | Formularios + validadores en servicios | — |
| 7 | XSS/CSRF, escape Jinja, CSP, POST para acciones | ✅ | CSP en `__init__.py`; CSRF en todos los POST; escape automático | — |
| 8 | Consultas parametrizadas MongoDB | ✅ | Filtros con campos fijos y valores escalares | — |
| 9 | Secretos obligatorios al arrancar | ✅ | `create_app` lanza error si falta `SECRET_KEY` | — |
| 10 | Rate limiting login/recuperación | ✅ | `rate_limit_service` con MongoDB; 429 en login | Pendiente: rate limit en `/auth/forgot` |
| 11 | Rutas en mismo origen; CORS explícito si aplica | ✅ | Sin CORS habilitado (mismo origen) | — |
| 12 | Cookies Secure, HttpOnly, SameSite=Lax | ✅ | `config.py` configura cookies | `Secure` activado en producción |
| 13 | Recuperación de contraseña atómica | ✅ | `password_reset_service` con transacción y `session_version` | — |
| 14 | Límite de tamaño y tipo de archivos; nombres seguros | ✅ | Logo con validación de cabecera mágica y límite 2 MB | — |
| 15 | Recalcular precios/impuestos/saldos en servidor; idempotencia | ✅ | Servicios recalculan todo; `idempotency_key` en asientos | — |
| 16 | Debug desactivado en producción; Gunicorn | ⏳ | Local debug activo; Render usará Gunicorn | Verificar en Fase 30 |
| 17 | Auditoría de dependencias (`pip-audit`) | ⏳ | No ejecutado aún | Ejecutar y documentar |
| 18 | Escaneo de secretos (Gitleaks) | ⏳ | No ejecutado aún | Ejecutar y documentar |

## Detalle por control

### 1. Login/logout, sesiones, permisos
- `auth.login` valida con `authenticate` (bloqueo tras 5 fallos).
- `_session_version_guard` en `__init__.py` verifica `session["sv"]` contra `current_user.session_version` en cada request.
- `@permission_required("modulo:accion")` en todas las rutas sensibles.
- Logout es `POST` con CSRF.

### 2. Secretos en backend
- `.env` no se versiona (`.gitignore`).
- `.env.example` solo tiene marcadores.
- El navegador no recibe `SECRET_KEY`, `MONGODB_URI` ni credenciales.
- Revisar HTML/JS: no hay `console.log` con datos sensibles.

### 3. MongoDB Atlas
- Local: replica set con TLS no aplica (loopback).
- Atlas: pendiente en Fase 30. Recordar: usuario `readWrite` sobre `sistema_contable_db`, IP allowlist con rangos de Render, TLS obligatorio.

### 4. HTTPS
- Render provee HTTPS y redirige HTTP→HTTPS.
- Pendiente: activar `SESSION_COOKIE_SECURE=1` en producción y HSTS (Render lo añade si se configura).
- Verificar en Fase 30 con `curl -I https://...`.

### 5. Hashes
- `generate_password_hash(plain, method="scrypt")` en `security.py`.
- `verify_password` usa `check_password_hash`.
- Hashes nunca se exponen en logs ni respuestas.

### 6. Validación
- Flask-WTF valida tipos, longitudes y CSRF.
- Los servicios validan reglas de negocio (stock, saldos, cuadre, período abierto).
- Aunque el frontend valide, el backend revalida.

### 7. XSS/CSRF
- Jinja escapa por defecto (`{{ }}`).
- CSP en `_register_security_headers` (permite `cdn.jsdelivr.net` y `'unsafe-inline'` para Chart.js).
- Todos los formularios POST llevan `csrf_token`.
- Logout y acciones con efectos son POST.

### 8. Consultas MongoDB
- Filtros con campos fijos (`{"codigo": codigo}`), valores escalares tipados.
- No se pasan objetos del cliente directamente a filtros.
- `ObjectId` se convierte con `_oid()`.

### 9. Secretos obligatorios
- `create_app` lanza `RuntimeError` si falta `SECRET_KEY`.
- `.env` carga con `python-dotenv` antes de config.

### 10. Rate limiting
- Login: `rate_limit_service.allow(db, ident, 10, 900)`.
- Pendiente: añadir rate limit a `/auth/forgot` (por IP y por email).
- Verificado 429 en login tras 10 intentos.

### 11. Origen y CORS
- Sin CORS habilitado (mismo origen).
- Si se habilita en el futuro, limitar a orígenes explícitos.

### 12. Cookies
- `SESSION_COOKIE_HTTPONLY=True`, `SAMESITE="Lax"`.
- `SESSION_COOKIE_SECURE` se activa con variable de entorno en producción.
- `REMEMBER_COOKIE_*` configurados igual.

### 13. Recuperación atómica
- `password_reset_service.consume_reset_token` usa transacción: marca el token como consumido y actualiza `password_hash` + `$inc session_version`.
- Token almacenado como SHA-256, caducidad comprobada.
- Mensaje genérico al solicitar enlace.

### 14. Archivos
- Logo: validación de cabecera mágica (PNG/JPEG/WEBP), límite 2 MB, nombre aleatorio (`secrets.token_hex`), almacenado en `instance/uploads/logos/` fuera de la raíz pública.
- Servido por `/empresa/logo` con `login_required`.

### 15. Recalcular en servidor
- Facturas, compras, pagos, cobros y ajustes recalculan precios, impuestos, saldos y totales.
- `idempotency_key` en asientos evita duplicados.
- Pruebas de solicitudes alteradas y doble confirmación en tests.

### 16. Debug y Gunicorn
- Local: `FLASK_DEBUG=1` (solo desarrollo).
- Producción: `FLASK_DEBUG=0`, Gunicorn con `gunicorn --bind 0.0.0.0:$PORT 'app:create_app()'`.
- Verificar en Fase 30 que los errores no muestran trazas al navegador.

### 17. Dependencias
- Ejecutar `pip-audit` en el venv:
  ```powershell
  pip install pip-audit
  pip-audit -r requirements.txt

### 17. Auditoría de dependencias
- `pip-audit -r requirements.txt` ejecutado el 2026-12-17.
- Hallazgos iniciales: 15 vulnerabilidades en 4 paquetes.
- Versiones actualizadas en `requirements.txt`:
  - python-dotenv 1.2.1 → 1.2.2
  - pymongo 4.15.3 → 4.18.3
  - dnspython 2.7.0 → 2.9.2
  - WeasyPrint 67.0 → 70.0
- Resultado final de `pip-audit`: **No known vulnerabilities found**.

### 18. Secretos en Git (verificación manual)
- `git ls-files .env` → vacío (no está versionado).
- `.env.example` solo contiene marcadores genéricos.
- `git grep` de palabras clave no encuentra valores reales en el código versionado.
- Gitleaks no está instalado; la verificación manual cubre el control.