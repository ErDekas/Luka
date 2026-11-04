"""Telemetría real para el panel de la interfaz (CPU, RAM y estado de Ollama)."""
import time

import psutil

from . import ollama


def esperar_ollama(bus, maximo: float = 120.0, cada: float = 3.0) -> bool:
    """En el arranque de Windows, Ollama puede tardar más que Luka. Espera hasta `maximo` segundos."""
    inicio, avisado = time.time(), False
    while time.time() - inicio < maximo:
        if ollama.modelos_instalados(timeout=2) is not None:
            return True
        if not avisado:
            bus.log("SYS", "Esperando a que Ollama arranque...")
            avisado = True
        time.sleep(cada)
    return False


def telemetria(bus, cada: float = 2.0):
    while True:
        bus.emitir(tipo="telemetria",
                   cpu=round(psutil.cpu_percent()),
                   mem=round(psutil.virtual_memory().percent),
                   ollama=ollama.modelos_instalados(timeout=1) is not None)
        time.sleep(cada)
