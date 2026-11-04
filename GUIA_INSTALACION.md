# Guía de instalación de Luka

Esta guía va de menos a más: con los **pasos 1–3** ya tienes un Luka funcionando. Los **pasos 4 y 5** (voz y oído 100 % locales) son opcionales y puedes hacerlos cuando quieras.

## Qué es cada pieza

| Pieza | Para qué sirve | Se instala con |
|---|---|---|
| **Ollama** | Programa que ejecuta modelos de lenguaje en tu PC. Es el "servidor" al que Luka le pregunta. | Instalador de ollama.com |
| **Modelo de Ollama** (`llama3.2`, `qwen2.5`...) | El "cerebro" en sí: un archivo grande (GB) que Ollama descarga y carga en memoria. Sin modelo, Ollama no responde nada. | `ollama pull <nombre>` |
| **Piper** | Motor de voz (texto → audio). Es el programa. | `pip` |
| **Voz de Piper** (`es_ES-davefx-medium`) | El "timbre": dos archivos (`.onnx` y `.onnx.json`) que Piper necesita para hablar. Sin voz, Piper no sabe hablar. | `python -m piper.download_voices` |
| **faster-whisper** | Reconocimiento de voz (audio → texto) en local. Descarga su modelo solo la primera vez. | `pip` |

Piper y faster-whisper son opcionales: si no están, Luka usa la voz de tu sistema (`pyttsx3`) y el reconocimiento de Google (necesita internet).

**Necesitas:** Python 3.12 (recomendado; entre 3.10 y 3.12 va bien, con 3.13 `PyAudio` puede no tener instalador), unos 10 GB libres y un micrófono si quieres hablarle.

---

## Si vienes de la versión «Jarvis»

El proyecto cambió de nombre: la carpeta es ahora `luka_app` y el paquete `luka`. Para pasarte sin perder nada:

1. Descomprime `luka_app.zip` en una carpeta **nueva** (no encima de la antigua).
2. Si ya habías descargado una voz de Piper, copia el contenido de tu `jarvis_app\voces\` a `luka_app\voces\` (así no la bajas otra vez). Si habías editado `config\aplicaciones.json`, copia también ese archivo.
3. Ejecuta `scripts\instalar.bat` en la carpeta nueva. El entorno `.venv` de la carpeta antigua **no se puede reutilizar** (los entornos virtuales no se mueven de sitio).
4. Tus notas (`jarvis_notas.txt`) y los proyectos generados (`jarvis_proyectos`) pasan solos a `luka_notas.txt` y `luka_proyectos` la primera vez que arranca Luka.
5. Si habías definido variables de entorno `JARVIS_MODELO`, `JARVIS_MODELO_CODIGO`, `JARVIS_WHISPER` o `JARVIS_PIPER_VOZ`, vuelve a definirlas con prefijo `LUKA_`.
6. Cuando todo funcione, borra la carpeta antigua. Si ya tenías el arranque automático de una versión anterior, no hay nada que quitar: es nuevo en esta.

---

## Paso 1 · Instalar Luka

### Windows (lo fácil)

Doble clic en **`scripts\instalar.bat`**. Hace esto por ti:
- Elige Python 3.12 / 3.11 / 3.10 si los tienes (mejor para el micrófono).
- Crea el entorno `.venv` (o lo recrea si estaba roto) e instala los paquetes base.
- Instala el micrófono (`PyAudio`) **aparte**: si falla, el resto queda instalado igualmente y Luka funciona con la caja de texto.
- Te pregunta si quieres instalar también el audio local (pasos 4 y 5).

Después, **para arrancar Luka usa siempre doble clic en `iniciar_luka.bat`**: ese archivo usa el entorno correcto, así que no tienes que activar nada ni abrir PowerShell.

> **Por qué importa el entorno:** si abres una terminal nueva y escribes `python main.py`, usas el Python del sistema, que no tiene los paquetes instalados dentro de `.venv`. De ahí viene el error `No module named 'webview'`. `iniciar_luka.bat` lo evita.

### A mano (macOS / Linux, o si prefieres)

Terminal dentro de la carpeta `luka_app`:

```bash
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-micro.txt   # micrófono; si falla, puedes seguir sin él
```

> Si PowerShell dice que la ejecución de scripts está deshabilitada, ejecuta una vez
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a activar el entorno.
> Sabrás que el entorno está activo porque el prompt empieza por `(.venv)`.

Ventana de escritorio (`pywebview`):
- **Windows:** usa el componente WebView2 de Edge, que ya viene con Windows 10/11. Si la ventana sale en blanco, instala el *WebView2 Runtime* desde Microsoft.
- **macOS:** no hace falta nada más.
- **Linux:** necesita GTK o Qt: `pip install "pywebview[qt]"` o, en Ubuntu/Debian, `sudo apt install python3-gi gir1.2-webkit2-4.1`. Además, `pyttsx3` necesita `sudo apt install espeak` y `PyAudio` necesita `sudo apt install portaudio19-dev`.

---

## Paso 2 · Ollama y un modelo (el cerebro)

1. Descarga e instala Ollama desde **https://ollama.com**. En Windows y macOS queda ejecutándose en segundo plano (icono junto al reloj). En Linux, si no arranca solo: `ollama serve`.
2. Descarga un modelo (se hace **una sola vez**, tarda según tu conexión):

   ```bash
   ollama pull llama3.2
   ```
3. Comprueba que está: `ollama list` debe mostrar `llama3.2:latest`.
4. Prueba que responde: `ollama run llama3.2` → escribe algo → `/bye` para salir.

### ¿Qué modelo elegir?

**Luka exige un modelo con soporte de herramientas ("tools")**, porque así decide qué acción ejecutar. No sirve cualquiera. Estos lo tienen:

| Modelo | Comando | Tamaño aprox. | RAM recomendada | Úsalo para |
|---|---|---|---|---|
| `llama3.2` (3B) | `ollama pull llama3.2` | ~2 GB | 8 GB | **Empezar.** Rápido y ligero |
| `qwen2.5:7b` | `ollama pull qwen2.5:7b` | ~4,7 GB | 16 GB | Entiende mejor las órdenes |
| `llama3.1:8b` | `ollama pull llama3.1:8b` | ~4,9 GB | 16 GB | Alternativa de calidad |
| `qwen2.5-coder:7b` | `ollama pull qwen2.5-coder:7b` | ~4,7 GB | 16 GB | **Solo para `generar_codigo`** |

Reglas prácticas:
- La RAM necesaria es aproximadamente el tamaño del modelo + 2–3 GB. Si el PC se arrastra o Luka tarda mucho, baja a un modelo más pequeño.
- La **primera** respuesta tarda más (el modelo se carga en memoria); las siguientes van mucho más rápido.
- Para saber si un modelo admite herramientas, mira su página en ollama.com/library: debe llevar la etiqueta **tools**.

### Cambiar de modelo

Luka tiene dos variables, con el **nombre exacto** que aparece en `ollama list`:

| Variable | Qué controla | Por defecto |
|---|---|---|
| `LUKA_MODELO` | El modelo con el que hablas y que decide las acciones | `llama3.2` |
| `LUKA_MODELO_CODIGO` | El modelo que escribe el código en `generar_codigo` | el mismo de arriba |

```powershell
# Windows PowerShell — solo para esta sesión:
$env:LUKA_MODELO = "qwen2.5:7b"
$env:LUKA_MODELO_CODIGO = "qwen2.5-coder:7b"
python main.py

# Windows — permanente (abre una terminal nueva después):
setx LUKA_MODELO "qwen2.5:7b"
```
```bash
# macOS / Linux:
export LUKA_MODELO="qwen2.5:7b"
export LUKA_MODELO_CODIGO="qwen2.5-coder:7b"
python main.py
```

> Si en el futuro quieres usar tu propio LLM en lugar de Ollama, la única pieza que habla con él es `luka/ollama.py` (función `chat`).

## Paso 3 · Arrancar Luka

Primero comprueba qué está listo y qué falta (en Windows: doble clic en `scripts\diagnostico.bat`):

```bash
python main.py --diagnostico
```

Verás líneas `[ OK ]`, `[AVISO]` (opcional, no bloquea) o `[FALLA]` (hay que arreglarlo). Cuando Ollama y el modelo estén en `[ OK ]`, arranca Luka (en Windows: doble clic en `iniciar_luka.bat`):

```bash
python main.py
```

Se abre la ventana de Luka. Puedes decir **"Luka, ..."**, pulsar el botón **MIC** (escucha una sola orden) o escribir en la caja de texto. Ejemplos: *"Luka, abre YouTube"*, *"Luka, anota comprar pilas"*, *"Luka, hazme un snake en Python"* (se guarda en `~/luka_proyectos/`).

Otras opciones: `--arranque` (modo inicio de Windows, ver más abajo), `--sin-ventana` (modo consola), `--texto` (sin micrófono), `--mudo` (sin voz), `--depurar` (herramientas de desarrollador de la ventana).

---

## Paso 4 (opcional) · Voz local con Piper

1. Instala Piper (con el entorno activado):

   ```bash
   pip install piper-tts
   ```
2. Descarga una voz **desde la carpeta raíz del proyecto**:

   ```bash
   python -m piper.download_voices --download-dir voces es_ES-davefx-medium
   ```
   Necesita internet y deja dos archivos en `voces/`: `es_ES-davefx-medium.onnx` y `es_ES-davefx-medium.onnx.json`. **Tienen que estar los dos.**
3. Pruébala (genera `prueba.wav`, ábrelo para oírlo):

   ```bash
   python -m piper -m voces/es_ES-davefx-medium.onnx -f prueba.wav -- "Hola, señor. Sistemas en línea."
   ```
4. Ejecuta `python main.py --diagnostico`: debe decir *"Voz Piper lista"*. A partir de ahí Luka la usa solo.

**Otra voz:** las voces disponibles están en https://huggingface.co/rhasspy/piper-voices (carpeta `es`). Descárgala con el mismo comando cambiando el nombre y dile a Luka cuál usar con `LUKA_PIPER_VOZ=voces/NOMBRE.onnx`.

Si Piper falla en mitad de una conversación, Luka avisa en el registro y cambia solo a la voz del sistema.

## Paso 5 (opcional) · Oído local con faster-whisper

```bash
pip install faster-whisper numpy
```

La primera vez que arranca descarga el modelo de reconocimiento (necesita internet) y tarda un poco. Se elige con `LUKA_WHISPER`:

| Valor | Tamaño aprox. | Cuándo |
|---|---|---|
| `tiny` / `base` | 75 / 140 MB | PC modesto; entiende peor |
| `small` (por defecto) | ~460 MB | Buen equilibrio |
| `medium` | ~1,5 GB | Mejor precisión, necesita un PC potente |

Con esto el reconocimiento funciona sin internet y sin enviar tu voz a ningún servidor.

(Los pasos 4 y 5 juntos: `pip install -r requirements-audio-local.txt`.)

---

## Arranque automático con Windows

Para que Luka se inicie solo al encender el PC e iniciar sesión:

- **Activar:** doble clic en `scripts\activar_arranque.bat`. Crea un acceso directo «Luka» en tu carpeta de Inicio (la que se abre con `Win + R` → `shell:startup`).
- **Desactivar:** doble clic en `scripts\desactivar_arranque.bat`, o desde el Administrador de tareas → pestaña *Inicio*.

Qué hace Luka cuando arranca así (`--arranque`):
- Sin ventana de consola (usa `pythonw.exe`).
- La ventana se abre **minimizada** en la barra de tareas: haz clic en ella cuando quieras ver el panel.
- **No saluda en voz alta** al iniciar sesión; escribe en el registro que está en marcha.
- **Espera a Ollama** hasta 2 minutos (en el arranque suele tardar más que Luka) y después queda escuchando la palabra «Luka».

Detalles útiles:
- Si algo falla en el arranque no verás nada en pantalla: **mira el archivo `luka.log`** (en la carpeta del proyecto). Si faltan paquetes, sí aparece un aviso emergente.
- Luka solo se abre **una vez**: si ya está en marcha y lo vuelves a abrir, te avisa y no duplica nada.
- Cerrar la ventana con la **X cierra Luka del todo**. Para dejarlo en segundo plano, minimízala.
- Ollama también debe arrancar con Windows. Normalmente se añade solo al inicio; compruébalo en el Administrador de tareas → *Inicio*.
- Si cambias la carpeta del proyecto de sitio, vuelve a ejecutar `scripts\instalar.bat` y `scripts\activar_arranque.bat`.

---

## Añadir aplicaciones: `config/aplicaciones.json`

Luka solo abre lo que está en este archivo (el LLM nunca ejecuta comandos libres). Se relee solo cuando lo guardas, **sin reiniciar**.

```json
"aplicaciones": {
  "godot": {
    "alias": ["motor de juegos"],
    "Windows": "C:\\Juegos\\Godot\\Godot.exe",
    "Darwin": "Godot",
    "Linux": "godot"
  }
}
```

- `alias`: otros nombres con los que puedes pedirla (opcional).
- Una entrada por sistema operativo (`Windows`, `Darwin` = macOS, `Linux`). Si falta el tuyo, esa app se ignora. Si el comando es igual en todos, usa la clave `"todos"`.
- **Windows:** nombre registrado (`calc`, `chrome`), ruta completa (con `\\` dobles) o un enlace como `steam://open/main`.
- **macOS:** el nombre de la app tal como sale en *Aplicaciones*.
- **Linux:** el nombre del ejecutable (compruébalo con `which godot`).
- Los **sitios web** van en `"sitios"` (`"nombre": "https://..."`, solo `http`/`https`).
- Los nombres que empiezan por `_` se ignoran (`_ejemplo_mi_juego` es una plantilla: quítale el `_` para activarla).

---

## Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `ModuleNotFoundError: No module named 'webview'` (o `psutil`, `requests`) | Estás usando un Python que no tiene los paquetes: terminal sin el entorno activado (el prompt no muestra `(.venv)`), instalación a medias o carpeta movida. **Solución:** `scripts\instalar.bat` y arrancar con `iniciar_luka.bat`. Luka ya detecta esto y muestra un aviso con el Python que está usando. |
| Luka no aparece al arrancar Windows | Abre `luka.log` para ver el error. Comprueba que `Luka` está en `shell:startup` y activado en el Administrador de tareas → *Inicio*. |
| «Luka ya se está ejecutando» | Ya hay una instancia abierta (quizá minimizada en la barra de tareas). Ciérrala con la X de su ventana. |
| `[FALLA] Ollama no responde` | Ollama no está en marcha. Ábrelo (o `ollama serve`) y reinicia Luka. |
| `Falta el modelo 'X'` / "no está descargado" | Ejecuta `ollama pull X` con el nombre exacto de `ollama list`. |
| "el modelo no admite herramientas" | Cambia a `llama3.2`, `llama3.1:8b` o `qwen2.5:7b`. |
| Luka tarda mucho en responder | Primera respuesta lenta = normal. Si siempre es lento, usa un modelo más pequeño. |
| `pip install PyAudio` falla | Usa Python 3.11 o 3.12. En Linux instala antes `portaudio19-dev`. Sin micrófono puedes usar `--texto` y la caja de texto. |
| La ventana sale en blanco (Windows) | Instala *WebView2 Runtime* de Microsoft. |
| No habla / suena robótico | Sin Piper se usa la voz del sistema. Haz el paso 4. En Linux instala `espeak`. |
| Se activa solo o no me entiende | Prueba `LUKA_WHISPER=base` o `medium`, y habla cerca del micro. Whisper puede "inventar" texto con ruido; solo reacciona si oye "Luka". |
| `abrir` dice "No encuentro '...'" | La ruta/nombre de esa app en `aplicaciones.json` no existe en tu equipo. |

---

## Estructura del proyecto

```
luka_app/
├── iniciar_luka.bat             # doble clic para arrancar (Windows)
├── main.py                      # punto de entrada
├── luka.log                     # se crea solo: mensajes y errores del arranque
├── requirements.txt             # dependencias base
├── requirements-micro.txt       # PyAudio (aparte, por si falla)
├── requirements-audio-local.txt # faster-whisper + Piper (opcional)
├── GUIA_INSTALACION.md
├── scripts/                     # instalar, diagnóstico y arranque automático (Windows)
├── config/
│   └── aplicaciones.json        # apps y sitios que puede abrir
├── interfaz/                    # tu diseño HTML (funciona sin internet)
│   ├── index.html
│   ├── estilos.css              # Tailwind ya compilado
│   ├── entrada.css              # fuente de estilos.css
│   └── fuentes/
├── voces/                       # voces de Piper (.onnx + .onnx.json)
└── luka/
    ├── config.py                # TODA la configuración y la personalidad
    ├── asistente.py             # bucle principal: voz/MIC/texto -> cerebro -> voz
    ├── cerebro.py               # function calling con el LLM
    ├── herramientas.py          # las acciones: abrir, buscar, anotar, generar_codigo...
    ├── catalogo.py              # lee aplicaciones.json
    ├── ollama.py                # cliente de Ollama (único punto que habla con el LLM)
    ├── voz.py  oido.py          # Piper/pyttsx3 · faster-whisper/Google
    ├── interfaz.py              # ventana de escritorio (pywebview) y puente con el HTML
    ├── bus.py  monitor.py       # eventos hacia la interfaz · CPU/RAM reales
    ├── diagnostico.py           # comprueba la instalación
    ├── instancia.py             # impide abrir Luka dos veces
    └── utilidades.py
```

**¿Dónde toco para...?**
- Cambiar la personalidad, el tratamiento o la palabra de activación → `luka/config.py`.
- Añadir una herramienta nueva → una función en la clase de `luka/herramientas.py`, su entrada en `self.acciones` y su `_tool(...)` en `esquema()`.
- Cambiar el diseño → `interfaz/index.html`. Si usas clases de Tailwind nuevas, recompila los estilos (necesita Node.js):
  `npx tailwindcss@3 -i interfaz/entrada.css -o interfaz/estilos.css --content interfaz/index.html --minify`
