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

### Forma recomendada

```bash
# Linux / macOS
cd Proyecto_Cotizador
./install.sh
./run.sh
```

```bat
:: Windows
cd Proyecto_Cotizador
install.bat
run.bat
```

- `install.sh` / `install.bat` crean `.venv`, instalan las dependencias y
  verifican Flask, python-docx, ReportLab y Pillow.
- `run.sh` / `run.bat` siempre usan el Python de `.venv`.

### Linux/macOS manual

```bash
cd Proyecto_Cotizador
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
.venv/bin/python app.py
```

### Windows manual

```powershell
cd Proyecto_Cotizador
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

> Si ves `ModuleNotFoundError: No module named 'flask'`, estás usando el Python
> global. Ejecuta `run.bat`/`run.sh` o `.venv\Scripts\python.exe app.py`.

## 3. Ejecutar la aplicación

```bash
# Linux/macOS
./run.sh
```

```bat
:: Windows
run.bat
```

Abre el navegador en:

```text
http://127.0.0.1:5000
```

Si el puerto está ocupado, cambia el puerto en `app.py`.

## 4. Funcionamiento básico

### 4.1 Dashboard
- Muestra estadísticas rápidas: cotizaciones totales, clientes y monto acumulado.
- Atajos: nueva cotización, registrar cliente, registrar vendedor, ajustar marca.

### 4.2 Configuración, marca y empresas emisoras
- La app permite guardar **varias empresas emisoras**.
- En la parte superior de **Configuración y marca**:
  - Pestañas para cambiar de empresa.
  - Botón **+ Agregar empresa**.
  - Botón **Marcar como predeterminada**.
  - Botón **Eliminar empresa** (si hay más de una).
- Cada empresa guarda:
  - **Datos:** nombre, NIT, dirección, ciudad, teléfono, correo, sitio web.
  - **Identidad visual:** logo, marca de agua, colores primario y acento.
  - **Valores por defecto:** IVA, moneda, prefijo del consecutivo, validez.
  - **Textos:** bienvenida, términos, forma de pago, entrega y nota del pie.
- En el formulario de cotización se elige la **empresa que emite**.
- Al eliminar una empresa, sus cotizaciones pasan a usar la predeterminada.

### 4.3 Catálogo de productos
- Menú **Productos**.
- Campos: SKU/referencia, nombre, categoría, descripción, precio unitario y estado.
- La categoría es **texto libre con sugerencias** (Sillas, Mesas, Escritorios,
  Almacenamiento, Accesorios, Servicios), así puedes crear nuevas cuando haga
  falta. Usa una sola dimensión: categoría = qué es; el material va en el
  nombre o la descripción.
- El IVA **no** se guarda por producto: se define en la cotización (global o
  manual por línea).
- En cada ítem de la cotización hay un selector **Producto guardado** que llena
  nombre, descripción y precio.
- El SKU queda preparado para una futura integración con `Proyecto_Productos`.

### 4.4 Clientes
- Directorio de clientes con: nombre, tipo (jurídica o natural), documento, contacto, correo, teléfono, dirección, ciudad.
- Autocompletado desde el formulario de cotización.

### 4.5 Vendedores
- Directorio de asesores comerciales: nombre, cargo, correo, teléfono.
- Se seleccionan al crear la cotización.

### 4.6 Cotizaciones

#### 4.6.1 Nueva cotización (formulario)
- **Datos de la cotización:** empresa emisora, número automático, estado, moneda,
  fecha (por defecto hoy), vigencia y ubicación.
- **Cliente:** selecciona un cliente registrado o escribe manualmente.
- **Vendedor:** selecciona un vendedor registrado o escribe manualmente.
- **Productos/servicios:**
  - Producto guardado del catálogo (opcional) para autocompletar.
  - Imagen opcional.
  - Nombre del producto/servicio.
  - Descripción (opcional).
  - Cantidad (entera).
  - Precio unitario.
  - Descuento (%) (opcional).
  - IVA: automático (global 19% o IVA personalizado) o manual por línea.
  - Total por línea calculado en tiempo real.
- **Transporte (sin IVA):** casilla para activarlo, valor y detalle. Se suma al
  total, no recibe descuento global y no genera IVA. En las condiciones
  comerciales se aclara que es un servicio adicional no incluido en la factura
  electrónica. En el resumen aparece después del IVA y antes del total.
- **Descuentos globales:** se aplican sobre el subtotal y el IVA se recalcula
  con IVA ponderado si hay tarifas mixtas.
- Exporta a PDF/Word con uno o varios clics.

#### 4.6.2 Estados
- Borrador, Enviada, Aprobada, Rechazada.

#### 4.6.3 Vista previa
- Muestra la cotización final en formato A4, sin exportar.

### 4.7 Exportar
- **PDF:** profesional con encabezado, logo/marca, título, cliente, vendedor, cuadro de productos, resumen, descripción de ítems, condiciones, firmas, pie de página y paginación.
- **Word:** documento compatible con Word/LibreOffice/Google Docs, similar al PDF.

### 4.8 Base de datos
- SQLite local en `data/cotizador.db`.
- Esta versión incluye datos de prueba generados para que sepas cómo se llenan.
- Migración automática: versiones anteriores con una sola empresa pasan a la
  tabla `companies` sin perder logos, textos ni cotizaciones.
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
  - `scripts/ejemplo_prueba.py`: genera clientes, vendedor, empresas, productos y cotización de prueba.
  - `install.sh`, `install.bat`: instalación rápida usando `.venv`.
  - `run.sh`, `run.bat`: iniciar la app con el Python de `.venv`.
- `README.md`: resumen del proyecto y características.
- `INSTALL.md`: guía rápida de instalación.
- `requirements.txt`: dependencias del proyecto.
