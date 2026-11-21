# Documentación del cotizador — paso a paso y funcionamiento

> ⚠️ **Aviso de IA:** esta aplicación y su documentación fueron creadas con IA en su 100%. No se analizó código previo; el código se construyó sobre funcionalidades implementadas. Para auditoría profunda, revisa el código tú mismo.

---

## 1. Requisitos previos

- Python 3.10+ (probado con Python 3.14).
- En Linux sin venv: instala `python3-venv` (Debian/Ubuntu) o usa un gestor de paquetes.
- En Windows: instala Python desde <https://www.python.org/downloads/windows/> marcando **Add Python to PATH**.
- En macOS: instala Python desde <https://www.python.org/downloads/mac/> o con Homebrew:
  ```bash
  brew install python3
  ```

## 2. Instalación paso a paso

### Linux/macOS (incluye venv)

```bash
cd Proyecto_Cotizador
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Si `python3 -m venv` no existe, alternativa sin venv:

```bash
pip install --user --break-system-packages -r requirements.txt
python3 app.py
```

### Windows

```powershell
cd Proyecto_Cotizador
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## 3. Ejecutar la aplicación

```bash
python app.py
```

Abre el navegador en:

```text
http://127.0.0.1:5000
```

Si el puerto está ocupado, cambia `app.run(port=5000)` o usa otro puerto manualmente.

## 4. Funcionamiento básico

### 4.1 Dashboard
- Muestra estadísticas rápidas: cotizaciones totales, clientes y monto acumulado.
- Atajos: nueva cotización, registrar cliente, registrar vendedor, ajustar marca.

### 4.2 Configuración y marca (EMPRESA)
- **Datos de la empresa:** nombre, NIT, dirección, ciudad, teléfono, correo, sitio web.
- **Identity visual:**
  - Logo de la empresa (PNG/JPG/WEBP).
  - Marca de agua (ideal PNG transparente).
  - Colores primario y acento.
  - IVA por defecto, moneda, prefijo, validez en días.
  - Textos por defecto: términos, forma de pago, tiempo de entrega, nota del pie.
  - **Bienvenida:** texto introductorio que aparece debajo del cliente.
- Para ver una vista previa de la marca, usa la columna lateral.

### 4.3 Clientes
- Directorio de clientes con: nombre, tipo (jurídica o natural), documento, contacto, correo, teléfono, dirección, ciudad.
- Autocompletado desde el formulario de cotización.

### 4.4 Vendedores
- Directorio de asesores comerciales: nombre, cargo, correo, teléfono.
- Seleccionan al crear cotización.

### 4.5 Cotizaciones

#### 5.1 Nueva cotización (formulario)
- **Datos de la cotización:** número automático, estado, moneda, fecha (por defecto hoy), vigencia, ubicación.
- **Cliente:** selecciona un cliente registrado o escribe manualmente.
- **Vendedor:** selecciona un vendedor registrado o escribe manualmente.
- **Productos/servicios:**
  - Imagen opcional.
  - Nombre del producto/servicio.
  - Descripción (opcional).
  - Cantidad (entera).
  - Precio unitario.
  - Descuento (%) (opcional).
  - IVA: automático (global 19% o IVA personalizado) o manual por línea.
  - Total por línea calculado en tiempo real.
- **Descuentos globales:** se aplica sobre el subtotal y el IVA se recalcula con IVA ponderado si hay tarifas mixtas.
- Exporta a PDF/Word con uno o varios clics.

#### 5.2 Estados
- Borrador, Enviada, Aprobada, Rechazada.

#### 5.3 Vista previa
- Muestra la cotización final en formato A4, sin exportar.

### 4.6 Exportar
- **PDF:** profesional con encabezado, logo/marca, título, cliente, vendedor, cuadro de productos, resumen, descripción de ítems, condiciones, firmas, pie de página y paginación.
- **Word:** documento compatible con Word/LibreOffice/Google Docs, similar al PDF.

### 4.7 Base de datos
- SQLite local en `data/cotizador.db`.
- Esta versión incluye datos de prueba generados para que sepas cómo se llenan.
- Backup recomendado: copia `data/cotizador.db` y `static/uploads/`.

## 5. Seguridad y buenas prácticas

- No exponer el puerto 5000 a Internet sin autenticación.
- Añade autenticación y CSRF si usas en red.
- HTTPS si lo publicas.
- Revisa permisos del usuario del sistema si lo pones en producción.
-usa un `SECRET_KEY` dinámico si lo pones en producción.
- Ejecuta `python3 app.py` desde la terminal; no lo alojes con `debug=True`.

## 6. Notas de desarrollo

- El código está organizado en MVC:
  - `models/`: SQLite y datos.
  - `services/`: cálculos, PDF, Word, branding.
  - `controllers/`: rutas Flask.
  - `views/`: plantillas Jinja2.
- Existen scripts opcionales:
  - `scripts/ejemplo_prueba.py`: genera clientes, vendedor y cotización de prueba.
  - `install.sh`, `install.bat`: instalación rápida.
- `README.md`: resumen del proyecto y características.
- `INSTALL.md`: guía rápida de instalación.
- `requirements.txt`: dependencias del proyecto.
