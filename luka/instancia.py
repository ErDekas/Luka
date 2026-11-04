"""Evita que Luka se abra dos veces (p. ej. el arranque automático + un doble clic tuyo)."""
import socket

PUERTO_BLOQUEO = 47831  # puerto local arbitrario usado solo como "candado"


def adquirir():
    """Devuelve un socket que hay que mantener vivo mientras corra la app, o None si ya hay otra instancia."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # Windows
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(("127.0.0.1", PUERTO_BLOQUEO))
        s.listen(1)
        return s
    except OSError:
        s.close()
        return None
