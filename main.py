#!/usr/bin/env python3
"""Punto de entrada de Luka.

    python main.py                 # aplicación de escritorio
    python main.py --arranque      # modo inicio de Windows: ventana minimizada y sin saludo hablado
    python main.py --diagnostico   # qué está instalado y qué falta
    python main.py --sin-ventana   # modo consola (sin interfaz gráfica)
    python main.py --texto --mudo  # sin micrófono y sin voz
"""
import argparse
import datetime
import importlib.util
import os
import queue
import sys
import threading
from pathlib import Path

from luka.bus import Bus

RAIZ = Path(__file__).resolve().parent
PAQUETES_PIP = {"webview": "pywebview"}  # módulo -> nombre en pip, cuando difieren


def redirigir_a_log():
    """Sin consola (pythonw.exe) los errores serían invisibles: todo va a luka.log."""
    ruta = RAIZ / "luka.log"
    try:
        if ruta.exists() and ruta.stat().st_size > 1_000_000:
            ruta.unlink()
        flujo = open(ruta, "a", encoding="utf-8", buffering=1)
    except OSError:
        return
    sys.stdout = sys.stderr = flujo
    print(f"\n=== Luka arrancando {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ===")


def avisar(mensaje: str, grafico: bool):
    """Muestra un error donde lo vas a ver: consola, o ventana emergente si no hay consola."""
    print(mensaje)
    if grafico and sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, mensaje, "Luka", 0x10)
        except Exception:
            pass


def modulos_que_faltan(modulos) -> list:
    return [m for m in modulos if importlib.util.find_spec(m) is None]


def imprimir_evento(ev):
    if ev.get("tipo") == "log":
        print(f"[{ev['emisor']}] {ev['texto']}", flush=True)


def leer_teclado(cola: queue.Queue):
    while True:
        try:
            linea = input().strip()
        except EOFError:
            return
        if linea:
            cola.put(("texto", linea))


def main():
    sin_consola = sys.stdout is None or sys.stderr is None  # pythonw.exe
    for flujo in (sys.stdout, sys.stderr):  # evita errores de codificación en la consola de Windows
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Luka, asistente de escritorio")
    ap.add_argument("--texto", action="store_true", help="sin micrófono")
    ap.add_argument("--mudo", action="store_true", help="no hablar en voz alta")
    ap.add_argument("--arranque", action="store_true", help="modo inicio de sesión (minimizado, sin saludo)")
    ap.add_argument("--sin-ventana", action="store_true", help="modo consola, sin interfaz gráfica")
    ap.add_argument("--diagnostico", action="store_true", help="comprobar la instalación y salir")
    ap.add_argument("--depurar", action="store_true", help="herramientas de desarrollador en la ventana")
    args = ap.parse_args()

    grafico = sin_consola or args.arranque
    if grafico:
        redirigir_a_log()

    # 1) Dependencias: el error más típico es ejecutar con un Python sin los paquetes instalados
    necesarios = ["psutil", "requests"] + ([] if args.sin_ventana else ["webview"])
    faltan = modulos_que_faltan(necesarios)
    if faltan:
        paquetes = ", ".join(PAQUETES_PIP.get(m, m) for m in faltan)
        avisar(f"Luka no puede arrancar: faltan paquetes de Python ({paquetes}).\n\n"
               f"Python en uso:\n{sys.executable}\n\n"
               "Lo más probable es que no estés usando el entorno de Luka (.venv) o que la instalación "
               "no terminara. Ejecuta scripts\\instalar.bat y arranca con iniciar_luka.bat.", grafico)
        sys.exit(1)

    if args.diagnostico:
        from luka.diagnostico import diagnostico
        marcas = {True: "[ OK ]", False: "[FALLA]", None: "[AVISO]"}
        for ok, mensaje in diagnostico():
            print(f"{marcas[ok]} {mensaje}")
        return

    # 2) Una sola instancia (el arranque automático + un doble clic abrirían dos)
    from luka import instancia
    candado = instancia.adquirir()
    if candado is None:
        avisar("Luka ya se está ejecutando.", grafico)
        return

    from luka.utilidades import migrar_datos_antiguos
    migrar_datos_antiguos()

    bus, cola = Bus(), queue.Queue()
    bus.suscribir(imprimir_evento)

    if args.sin_ventana:
        from luka.asistente import Asistente
        asistente = Asistente(bus, cola, mudo=args.mudo, texto=args.texto)
        threading.Thread(target=leer_teclado, args=(cola,), daemon=True).start()
        try:
            asistente.bucle(saludar=not args.arranque)
        except KeyboardInterrupt:
            print("\nApagando sistemas.")
        sys.stdout.flush()
        os._exit(0)  # el hilo del teclado puede seguir bloqueado en input()
    else:
        from luka import interfaz
        interfaz.iniciar(bus, cola, mudo=args.mudo, texto=args.texto,
                         depurar=args.depurar, arranque=args.arranque)


if __name__ == "__main__":
    main()
