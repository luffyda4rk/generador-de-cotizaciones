# Instalación y desarrollo en Linux, macOS y Windows

El proyecto es una app Python/Flask con SQLite y no requiere instalador nativo.
Los datos se guardan en `data/cotizador.db` y los archivos en `static/uploads/`.

## Instaladores rápidos (recomendado)

- **Linux/macOS:** `./install.sh`
- **Windows:** doble clic en `install.bat`

El instalador:

1. Busca Python 3.10 o superior.
2. Crea el entorno virtual `.venv` dentro de la carpeta del proyecto.
3. Instala las dependencias **dentro de `.venv`**.
4. Verifica que Flask, python-docx, ReportLab y Pillow se puedan importar.
5. Crea datos de ejemplo (clientes, vendedor, empresas, productos y cotización).

Para abrir la aplicación:

- **Windows:** doble clic en `run.bat`.
- **Linux/macOS:** `./run.sh`.

`run.bat` y `run.sh` usan siempre `.venv`, así que no dependen del Python global
ni de que el entorno virtual esté activado.

> Consulta `DOCUMENTACION.md` para la guía funcional y `README.md` para el
> resumen del proyecto.

## Requisitos previos

- Python 3.10+ (desarrollo probado con Python 3.14).
- En Windows, al instalar Python marca **Add Python to PATH**.
- En Debian/Ubuntu, si falta el módulo de entornos virtuales:

```bash
sudo apt install python3 python3-venv
```

## Windows: instalación paso a paso

1. Instala Python desde <https://www.python.org/downloads/windows/>.
2. Marca **Add Python to PATH** durante la instalación.
3. Abre la carpeta del proyecto.
4. Doble clic en `install.bat`.
5. Cuando termine, doble clic en `run.bat`.
6. El navegador abrirá <http://127.0.0.1:5000>.

### Error `ModuleNotFoundError: No module named 'flask'`

Ese error aparece cuando se ejecuta `app.py` con el Python global en lugar del
Python del entorno virtual. Solución:

- Usa `run.bat` (Windows) o `./run.sh` (Linux/macOS), **no** hagas doble clic
  directamente en `app.py`.
- O ejecuta manualmente desde la carpeta del proyecto:

```bat
.venv\Scripts\python.exe app.py
```

Si `.venv` no existe, ejecuta primero `install.bat`.

También puedes verificar la instalación con:

```bat
.venv\Scripts\python.exe -c "import flask, docx, reportlab, PIL; print('OK')"
```

### El instalador no encuentra Python

- Reinstala Python marcando **Add Python to PATH**.
- O abre `cmd` y prueba `py -3 --version` y `python --version`.
- Si `py` funciona pero `python` no, el instalador usará `py -3`
  automáticamente.

### La instalación de dependencias falla

- Revisa la conexión a internet.
- Ejecuta `install.bat` de nuevo.
- Si usas un proxy/antivirus, permite que `pip` acceda a
  <https://pypi.org>.

## Linux / macOS: instalación paso a paso

```bash
cd Proyecto_Cotizador
./install.sh
./run.sh
```

Si `./install.sh` no tiene permisos de ejecución:

```bash
chmod +x install.sh run.sh
./install.sh
```

### Instalación manual

```bash
cd Proyecto_Cotizador
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## Ejecutar

```bash
# Linux/macOS
./run.sh

# Windows
run.bat
```

Abre el navegador en: <http://127.0.0.1:5000>

## Información que no se borra

No borres estas rutas si quieres conservar tu información:

- `data/cotizador.db` (empresas, clientes, vendedores, productos y cotizaciones).
- `static/uploads/branding/` (logos y marcas de agua).
- `static/uploads/items/` (imágenes de ítems).
- `static/uploads/cache/` (caché generada).

Si quieres una instalación visual (`.exe`/instalador), puedes empaquetar con
`PyInstaller`; la app funciona igual en local y no guarda estado fuera de
`data/` y `static/uploads/`.
