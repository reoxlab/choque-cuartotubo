"""Dinámica unidimensional de dos bloques iguales en el arco y el suelo."""

from dataclasses import dataclass
from math import cos, pi, sin

import numpy as np

M, G, R, B = 1.0, 9.81, 0.50, 0.20
XB, XW, L0, K, MU = 1.0, 2.60, 0.80, 20.0, 0.08
MU_SPEC = 0.10
XC, DT, DURACION = XW - L0, 0.0001, 15
RESTITUCIONES = (0.2, 0.9)


@dataclass(frozen=True)
class Choque:
    """Instante en segundos, velocidades en m/s y energías cinéticas en J."""

    tiempo: float
    antes: tuple
    despues: tuple
    energia_antes: float
    energia_despues: float


def compresion(x):
    """Devuelve la compresión en metros a partir del centro x del bloque 2."""
    return max(0.0, x + B / 2 - XC)


def cinetica(v1, v2):
    """Devuelve la energía cinética conjunta en J para velocidades en m/s."""
    return M * (v1*v1 + v2*v2) / 2


def choque(v1, v2, e):
    """Devuelve las velocidades posteriores en m/s a partir de las previas y e."""
    centro = (v1 + v2) / 2
    rebote = e * (v1 - v2) / 2
    return centro - rebote, centro + rebote


def avanzar(x, v, dt, primero, mu=MU):
    """Devuelve posición y velocidad en SI tras dt s para el bloque indicado, con coeficiente de fricción mu.

    En el arco x es longitud firmada desde el pie. En el suelo se usa
    fuerza media del resorte y se corta el recorrido al detenerse por roce.
    """
    if primero and x < 0:
        nuevo = x + dt * v
        for _ in range(3):
            final_arco = min(0.0, nuevo)
            mitad = (final_arco - x) / (2 * R)
            sinc = sin(mitad) / mitad if mitad else 1.0
            a = G * sin(-(x + final_arco) / (2 * R)) * sinc
            if nuevo > 0:
                a *= (final_arco - x) / (nuevo - x)
            vf = v + dt * a
            nuevo = x + dt * (v + vf) / 2
        return nuevo, vf

    fuerza = 0.0 if primero else -K * compresion(x) / M
    roce = mu * G
    if v == 0 and abs(fuerza) <= roce:
        return x, 0.0
    sentido = 1 if (v > 0 or (v == 0 and fuerza > 0)) else -1
    nuevo = x + dt * v
    for _ in range(3):
        if not primero:
            inicio, final = compresion(x), compresion(nuevo)
            fuerza = -K * (inicio + final) / (2 * M)
            if (inicio == 0 or final == 0) and nuevo != x:
                fuerza *= abs(final - inicio) / abs(nuevo - x)
        a = fuerza - sentido * roce
        vf = v + dt * a
        nuevo = x + dt * (v + vf) / 2
    if vf * sentido < 0:
        parada = -v / a
        return x + parada * v / 2, 0.0
    return nuevo, vf


def estado(x1, v1, x2, v2):
    """Devuelve posiciones, velocidades y energías cinética y total en SI."""
    ec = cinetica(v1, v2)
    altura = R * (1 - cos(min(0.0, x1) / R))
    return x1, v1, x2, v2, ec, ec + M * G * altura + K * compresion(x2)**2 / 2


def simular(e, dt=DT, mu=MU):
    """Integra 15 s con restitución e, paso dt en s y fricción mu.

    Devuelve las muestras, el registro de choques y la rapidez en el pie.
    El contacto se localiza por bisección dentro del paso de integración.
    """
    n = round(DURACION / dt)
    datos = np.empty((n + 1, 6))
    x1, v1, x2, v2 = -pi * R / 2, 0.0, XB, 0.0
    datos[0] = estado(x1, v1, x2, v2)
    eventos = []
    pie = None
    for i in range(1, n + 1):
        p1, u1 = avanzar(x1, v1, dt, True, mu)
        p2, u2 = avanzar(x2, v2, dt, False, mu)
        if pie is None and x1 < 0 <= p1:
            pie = v1 + (u1 - v1) * (-x1 / (p1 - x1))
        if p2 - p1 < B:
            bajo, alto = 0.0, dt
            for _ in range(30):
                t = (bajo + alto) / 2
                c1, a1 = avanzar(x1, v1, t, True, mu)
                c2, a2 = avanzar(x2, v2, t, False, mu)
                if c2 - c1 < B:
                    alto = t
                else:
                    bajo = t
            t = alto
            c1, a1 = avanzar(x1, v1, t, True, mu)
            c2, a2 = avanzar(x2, v2, t, False, mu)
            d1, d2 = choque(a1, a2, e)
            eventos.append(Choque((i - 1)*dt + t, (a1, a2), (d1, d2),
                                  cinetica(a1, a2), cinetica(d1, d2)))
            p1, u1 = avanzar(c1, d1, dt - t, True, mu)
            p2, u2 = avanzar(c1 + B, d2, dt - t, False, mu)
        x1, v1, x2, v2 = p1, u1, p2, u2
        datos[i] = estado(x1, v1, x2, v2)
    return datos, eventos, pie
