"""Salida de voz: Piper (local, mejor calidad) si está disponible; si no, pyttsx3."""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

from . import config
from .utilidades import reproducir_wav

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


class Voz:
    def __init__(self, bus, silenciar: bool = False):
        self.bus = bus
        self.piper = None
        self.motor = None
        if silenciar:
            return
        json_voz = config.PIPER_VOZ.with_name(config.PIPER_VOZ.name + ".json")
        if importlib.util.find_spec("piper") and config.PIPER_VOZ.exists() and json_voz.exists():
            self.piper = config.PIPER_VOZ
            try:  # algunas voces tienen varios hablantes
                self.hablante = json.loads(json_voz.read_text(encoding="utf-8")).get("speaker_id_map", {})
            except (ValueError, OSError):
                self.hablante = {}
            self._refrescar_speaker()
            bus.log("SYS", "Voz: Piper (local).")
        else:
            self._iniciar_pyttsx3()

    def _refrescar_speaker(self):
        """Crea la lista de argumentos de piper según la voz cargada."""
        args = ["--length-scale", "0.95", "--noise-scale", "0.75", "--sentence-silence", "0.25"]
        if ( elegido := config.HABLANTE_PIPER ) and elegido in self.hablante:
            args += ["--speaker", str(self.hablante[elegido])]
        self.args_piper = args

    def _iniciar_pyttsx3(self):
        if not pyttsx3:
            self.bus.log("SYS", "Sin motor de voz instalado: solo responderé por escrito.", error=True)
            return
        try:
            self.motor = pyttsx3.init()
            self.motor.setProperty("rate", 175)
            claves = ("spanish", "español", "es-es", "es_es", "es-mx", "es_mx", "es-us")
            for v in self.motor.getProperty("voices"):
                if any(c in f"{v.id} {v.name}".lower() for c in claves):
                    self.motor.setProperty("voice", v.id)
                    break
            self.bus.log("SYS", "Voz: pyttsx3 (la del sistema).")
        except Exception as e:
            self.bus.log("SYS", f"Voz desactivada: {e}", error=True)
            self.motor = None

    def _hablar_piper(self, texto: str):
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp.close()
        try:
            # Parámetros afinados para que suene natural: algo de entonación (ruido),
            # ritmo vivo y pausas cortas entre frases (ni esperas ni velocidad de metralleta)
            subprocess.run([sys.executable, "-m", "piper", "-m", str(self.piper), "-f", tmp.name,
                            *self.args_piper],
                           input=texto.encode("utf-8"), check=True, timeout=60,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            reproducir_wav(tmp.name)
        finally:
            os.unlink(tmp.name)

    @staticmethod
    def _limpiar(texto: str) -> str:
        """Devuelve SOLO la parte pronunciable: letras, números y espacios.

        Quita toda puntuación, símbolos y emojis, y elimina las marcas diacríticas
        (descompone «á» -> «a + tilde» y tira la tilde) porque el fonemizador del
        español puede llegar a leerlas como «símbolo de tilde».
        """
        sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto)
                             if unicodedata.category(c) != "Mn")  # fuera tildes y diéresis
        legible = "".join(c for c in sin_tildes if c.isalnum() or c.isspace())
        return re.sub(r"\s+", " ", legible).strip()

    def decir(self, texto: str):
        texto = texto.strip()
        if not texto:
            return
        self.bus.log("LUKA", texto)          # en el chat se ve siempre bien escrito
        hablado = self._limpiar(texto)       # a la voz le llega la versión limpia
        if not hablado:
            return
        if not (self.piper or self.motor):
            return
        self.bus.estado("speaking")
        try:
            if self.piper:
                try:
                    self._hablar_piper(hablado)
                except Exception as e:  # Piper falló: caemos a pyttsx3 para no quedarnos mudos
                    self.bus.log("SYS", f"Piper falló ({e}). Cambio a la voz del sistema.", error=True)
                    self.piper = None
                    self._iniciar_pyttsx3()
            if self.motor:
                self.motor.say(hablado)
                self.motor.runAndWait()
        except RuntimeError:
            pass
        finally:
            self.bus.estado("idle")
