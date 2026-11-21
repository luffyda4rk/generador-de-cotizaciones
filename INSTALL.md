# Instalación y desarrollo en Linux, macOS y Windows

El proyecto es una app Python/Flask con SQLite y no requiere instalador nativo. Si se ejecuta en local, **no se borra nada de la información adicional**: los datos se guardan en `data/cotizador.db` y los archivos en `static/uploads/`. Si quieres un instalador visual, la forma recomendada es con `PyInstaller` o crear un paquete con `pipx`, pero los pasos siguientes funcionan directamente en Linux, macOS y Windows.

## Instaladores rápidos

- **Linux/macOS:** `./install.sh`
- **Windows:** doble clic en `install.bat` (usa cmd/PowerShell).

Ambos crean entorno virtual, instalan dependencias y crean **datos de prueba** (clientes, vendedor y cotización de ejemplo) para que sepas cómo se llenan los campos.

> Consulta `DOCUMENTACION.md` para una guía detallada paso a paso, funcionamiento de la app, cómo llenar campos y seguridad.

## Requisitos previos

- Python 3.10+ (desarrollo probado con Python 3.14).

### Linux

```bash
cd Proyecto_Cotizador
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Si en alguna distribución `python3 -m venv` no existe (por ejemplo, por `python3-venv` ausente):

```bash
# Debian/Ubuntu
sudo apt install python3-venv
```

O sin venv (forma más simple para local):

```bash
pip install --user --break-system-packages -r requirements.txt
python3 app.py
```

### macOS

Instala Python desde <https://www.python.org/downloads/mac/> o usa Homebrew:

```bash
brew install python3
cd Proyecto_Cotizador
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

### Windows

Instala Python desde <https://www.python.org/downloads/windows/> marcando **Add Python to PATH**.

```bash
cd Proyecto_Cotizador
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

O usa PowerShell:

```powershell
cd Proyecto_Cotizador
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Ejecutar

Una vez activado el entorno virtual:

```bash
python app.py
```

Abre el navegador en: <http://127.0.0.1:5000>

## Información que no se borra

Si alguien abre la app en local, **no borres**:

- `data/cotizador.db` (base de datos de clientes, vendedores, cotizaciones, configuración).
- `static/uploads/branding/` (logo y marca de agua).
- `static/uploads/items/` (imágenes de ítems).
- `static/uploads/cache/` (caché generada).

Si quieres una instalación visual (exe/app/installer), puedes empaquetar con `PyInstaller`; la app funciona igual en local y no guarda estado fuera de `data/` y `static/uploads/`.
