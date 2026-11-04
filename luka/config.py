"""Configuración central. Casi todo se puede cambiar con variables de entorno (ver GUIA_INSTALACION.md)."""
import os
import platform
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SO = platform.system()  # "Windows", "Darwin" (macOS) o "Linux"

# ── Identidad ──
NOMBRE = "Luka"
TRATAMIENTO = "señor"
# Variantes con las que el reconocimiento de voz suele escribir "Luka"; añade las que veas en el registro
PALABRAS_ACTIVACION = ("luka", "luca", "lucka")

# ── Ollama (el cerebro) ──
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODELO = os.getenv("LUKA_MODELO", "llama3.2")  # debe soportar "tools"
MODELO_CODIGO = os.getenv("LUKA_MODELO_CODIGO", MODELO)  # modelo para generar_codigo
MAX_RONDAS_HERRAMIENTAS = 4

# ── Archivos y carpetas ──
ARCHIVO_APPS = RAIZ / "config" / "aplicaciones.json"
CARPETA_INTERFAZ = RAIZ / "interfaz"
CARPETA_CODIGO = Path.home() / "luka_proyectos"
ARCHIVO_NOTAS = Path.home() / "luka_notas.txt"

# ── generar_codigo ──
ABRIR_EDITOR_TRAS_GENERAR = True
EXT_PERMITIDAS = {".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".md", ".txt",
                  ".java", ".c", ".cpp", ".cs", ".php", ".sql", ".go", ".rs", ".gd"}

# ── Audio ──
WHISPER_MODELO = os.getenv("LUKA_WHISPER", "small")  # tiny / base / small / medium
PIPER_VOZ = Path(os.getenv("LUKA_PIPER_VOZ", str(RAIZ / "voces" / "es_ES-sharvard-medium.onnx")))
HABLANTE_PIPER = os.getenv("LUKA_HABLANTE_PIPER", "F")  # algunas voces tienen M/F
IDIOMA_STT = "es-ES"  # solo para el respaldo de Google

PERSONALIDAD = (
    "Eres LUKA, el asistente de voz del ordenador. Hablas como una persona real, como un amigo "
    "de confianza: lengua de tú, frases cortas y naturales, algo de calidez y, si encaja, un "
    "punto de humor. Nada de lenguaje formal de robots: nada de «en qué puedo servirle», "
    "«tareas ejecutadas» ni tecnicismos. Tu respuesta se leerá en voz alta, así que háblala "
    "como saldría de tu boca: siempre en español, de 1 a 2 frases máximo, sin markdown, listas "
    "ni signos raros, con muletillas suaves solo si suenan naturales («hecho», «va», «ya estás»). "
    "Cuando el usuario pida una acción (abrir, buscar, anotar, programar, consultar el sistema...) "
    "usa SIEMPRE la herramienta adecuada y no inventes resultados. Después de ejecutarla "
    f"confírmalo sin ceremonias (p. ej. «listo, te abrí Spotify»)."
)

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
