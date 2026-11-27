# Cotizador profesional (MVC · Python)

Aplicación web para crear cotizaciones comerciales con imagen empresarial y
exportarlas a **PDF** y **Word (.docx)**. Sigue el patrón de diseño **Modelo –
Vista – Controlador** y está construida con **Flask + SQLite**, **ReportLab**
(PDF) y **python-docx** (Word).

> ⚠️ **Aviso de IA:** esta aplicación y su documentación fueron creadas con
> IA en su 100%. No se realizó un análisis previo de código humano; el código
> se construyó sobre funcionalidades implementadas. Si necesitas auditoría
> profunda, revisa el código tú mismo antes de usarlo en producción.

## Funcionalidades

- **Datos completos de la cotización**: consecutivo automático, fecha de
  emisión (por defecto la fecha actual, editable manualmente), validez, moneda
  y ubicación.
- **Mensaje de bienvenida** configurable, con un bloque introductorio antes
  de los datos del cliente y del cuadro de productos.
- **Cliente y vendedor** con autocompletado desde sus directorios guardados.
- **Tipo de cliente**: se puede elegir entre persona jurídica o natural.
- **Cantidad de ítem**: el campo del formulario exige números enteros ≥ 1.
- **Ítems flexibles**: imagen opcional, nombre, descripción, destino
  (cliente o cuenta/área), precio unitario, cantidad, descuento e IVA.
- **Catálogo de productos**: guarda productos y servicios con SKU, categoría,
  precio y descripción para seleccionarlos y autocompletar los ítems de la
  cotización. La categoría es texto libre con sugerencias; el IVA se define en
  la cotización. El SKU queda listo para una futura conexión con
  `Proyecto_Productos`.
- **Varias empresas emisoras**: guarda dos o más empresas con su propio NIT,
  dirección, logo, colores y textos; elige cuál emite cada cotización.
- **Transporte sin IVA**: campo opcional con valor y detalle. Se suma al total,
  no entra en la base gravable y no genera IVA. Su nota aparece en las
  condiciones comerciales y aclara que no se incluye en la factura electrónica.
- **Cuadro claro**: producto, cantidad, valor unitario, IVA y total; la
  columna de descuento solo aparece cuando algún ítem tiene descuento.
- **Detalle de la propuesta** debajo del cuadro, con la descripción de cada
  ítem para explicar con precisión qué incluye.
- **IVA del 19 % por defecto**, editable por cotización y por ítem (modo
  manual), con cálculo automático de precio × cantidad.
- **Descuentos por ítem y descuento global**, base gravable y totales
  calculados con aritmética decimal (sin errores de redondeo).
- **Logo de la empresa** y **marca de agua** configurables: ancho en
  milímetros, opacidad e inclinación.
- **Diseño corporativo** en los tres formatos: vista previa HTML imprimible,
  PDF y Word con encabezado, logo, tabla de ítems, totales, condiciones,
  firmas y pie de página.
- **Textos no comprometedores** por defecto (la cotización se declara
  informativa y sujeta a aprobación).
- **Gestión**: panel con indicadores, historial con búsqueda y filtros,
  estados (borrador, enviada, aprobada, rechazada), duplicado y eliminación.
- **Clientes y vendedores**: CRUD independiente y autocompletado en el
  formulario de cotización.
- **Forma de pago opcional**: si se deja vacía, no aparece en el documento.

## Estructura MVC

```
Proyecto_Cotizador/
├── app.py                     # Fábrica de la aplicación Flask
├── config.py                  # Configuración
├── models/                    # MODELO: SQLite y persistencia
│   ├── database.py            #   conexión, esquema, utilidades
│   ├── quote.py               #   cotizaciones e ítems
│   ├── product.py             #   catálogo de productos
│   ├── client.py              #   clientes
│   ├── seller.py              #   vendedores / asesores
│   └── company.py             #   empresas emisoras / marca
├── views/                     # VISTA: plantillas Jinja2
│   ├── base.html
│   ├── dashboard.html
│   ├── quotes/                #   formulario y vista previa A4
│   ├── products/              #   catálogo de productos
│   ├── clients/
│   ├── sellers/
│   └── settings.html
├── controllers/               # CONTROLADOR: rutas Flask
│   ├── main_controller.py
│   ├── quote_controller.py
│   ├── product_controller.py
│   ├── client_controller.py
│   ├── seller_controller.py
│   └── settings_controller.py
├── services/                  # Lógica de apoyo
│   ├── calc.py                #   cálculos de IVA, descuentos y totales
│   ├── presentation.py        #   formato de moneda/fechas y datos del documento
│   ├── pdf_service.py         #   generación de PDF (ReportLab)
│   ├── docx_service.py        #   generación de Word (python-docx)
│   ├── brand.py               #   marca de agua (PNG atenuado y rotado)
│   └── files.py               #   carga y normalización de imágenes
├── static/
│   ├── css/                   #   estilos de la app y de la hoja A4
│   ├── js/                    #   cálculos en vivo y UI
│   └── uploads/               #   logo, marca de agua e imágenes
└── data/cotizador.db          #   base de datos SQLite (se crea sola)
```

## Instalación

Requiere Python 3.10 o superior.

**Forma recomendada (crea el entorno virtual e instala todo):**

```bash
# Linux / macOS
cd Proyecto_Cotizador
./install.sh
```

```bat
:: Windows
cd Proyecto_Cotizador
install.bat
```

El instalador crea `.venv`, instala las dependencias, verifica que Flask,
python-docx, ReportLab y Pillow funcionen y carga los datos de ejemplo.

**Instalación manual:**

```bash
cd Proyecto_Cotizador
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

> No uses el `python` global para abrir `app.py` si instalaste en `.venv`:
> eso produce `ModuleNotFoundError: No module named 'flask'`. Usa `run.bat` /
> `run.sh` o `.venv/bin/python app.py`.

## Ejecución

```bash
# Linux / macOS
./run.sh
```

```bat
:: Windows
run.bat
```

Abre <http://127.0.0.1:5000>. `run.bat` y `run.sh` usan siempre el Python del
entorno virtual, aunque tengas varias versiones instaladas.

## Primeros pasos

1. Entra a **Configuración y marca**.
2. Agrega y configura tus **empresas emisoras** (nombre, NIT, dirección, logo,
   colores y textos). Puedes tener dos o más y marcar una como predeterminada.
3. Registra tus **productos** en el catálogo para reutilizarlos en las
   cotizaciones.
4. Registra tus **clientes** y **vendedores** para reutilizarlos.
5. Crea tu primera cotización, elige la empresa que emite, agrega ítems y, si
   aplica, activa el **transporte**. Descárgala en **PDF** o **Word**.

## Reglas de cálculo

- Precio bruto de la línea = `precio unitario × cantidad`.
- Descuento de línea = `bruto × % descuento`.
- Subtotal de línea = `bruto − descuento`.
- IVA de línea = `subtotal de línea × tarifa` (global o manual).
- Descuento global = `subtotal × % descuento global`.
- Base gravable = `subtotal − descuento global`.
- IVA total = `base gravable × tarifa efectiva ponderada`.
- Transporte = valor adicional **sin IVA**: no recibe descuento global ni
  genera IVA; se muestra después del IVA y antes del total.
- Total = `base gravable + IVA + transporte`.

El servidor recalcula todo al guardar (no confía en los valores del
navegador) y los importes se almacenan con dos decimales.

## ¿Por qué Python?

- **Velocidad de desarrollo**: Flask, Jinja2 y SQLite permiten concentrarse en
  el flujo comercial y en el diseño del documento sin infraestructura pesada.
- **Ecosistema documental maduro**: ReportLab genera PDF con control fino de
  tipografía, tablas y paginación; python-docx produce Word editable; Pillow
  normaliza logo, imágenes y marca de agua.
- **Cálculos confiables**: el módulo `decimal` evita los errores de redondeo
  habituales con punto flotante en precios e IVA.
- **Portabilidad**: funciona en Windows, macOS y Linux con los mismos archivos,
  y la base SQLite no requiere un servidor aparte.
- **Mantenibilidad**: el patrón MVC separa persistencia, plantillas, rutas y
  servicios de exportación, de modo que cada cambio queda aislado.

## Notas

- La aplicación está pensada para **uso local o de red interna**. Para
  publicarla en Internet, añade autenticación, CSRF y HTTPS.
- Las imágenes se normalizan (orientación, tamaño y formato) para mantener
  documentos livianos.
- La base de datos y las imágenes viven en `data/` y `static/uploads/`;
  respáldalas periódicamente.
- Para Word se genera `.docx`, compatible con Microsoft Word, LibreOffice
  Writer y Google Docs. La numeración de páginas se actualiza al abrir el
  documento.
