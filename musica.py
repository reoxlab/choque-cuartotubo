"""Síntesis de música ambiental propia bajo dominio público CC0 1.0 para Reox Lab.

Genera algorítmicamente en Python una pista estéreo de 45,0 s a 48 kHz
sincronizada con las siete fases del esqueleto maestro v1.1.0 de
``choque-cuartotubo``, sin muestras externas ni atribución de terceros.
"""

from __future__ import annotations

import math
from pathlib import Path
import wave

import numpy as np

DURACION_AUDIO_S = 45.0
TASA_MUESTREO = 48000
LICENCIA_AUDIO = "CC0 1.0 Universal (Dominio Público)"
OBRA_AUTOR = "Reox Lab · Síntesis digital algorítmica en Python (CC0 1.0)"


def nota_a_hz(semitonos_desde_la4: int) -> float:
    """Convierte un desplazamiento en semitonos desde La4 (440 Hz) a hercios."""
    return 440.0 * (2.0 ** (semitonos_desde_la4 / 12.0))


def _agregar_colchon(
    canal_i: np.ndarray,
    canal_d: np.ndarray,
    t_ini: float,
    t_fin: float,
    notas_semi: tuple[int, ...],
    amplitud: float,
    tasa: int,
) -> None:
    """Superpone un colchón armónico estéreo suave entre ``t_ini`` y ``t_fin``."""
    i0 = max(0, int(round(t_ini * tasa)))
    i1 = min(len(canal_i), int(round(t_fin * tasa)))
    if i1 <= i0 or not notas_semi:
        return
    t = np.arange(i1 - i0, dtype=np.float64) / tasa
    dur = (i1 - i0) / float(tasa)
    subida = min(0.75, dur * 0.25)
    bajada = min(0.95, dur * 0.30)
    envolvente = np.minimum(t / max(subida, 1e-4), 1.0) * np.minimum((dur - t) / max(bajada, 1e-4), 1.0)
    modulacion = 1.0 + 0.05 * np.sin(2.0 * math.pi * 0.35 * t)

    total_voces = len(notas_semi)
    for k, semi in enumerate(notas_semi):
        f = nota_a_hz(semi)
        pan = -0.35 + 0.70 * (k / max(1, total_voces - 1)) if total_voces > 1 else 0.0
        gi = math.sqrt(0.5 * (1.0 - pan))
        gd = math.sqrt(0.5 * (1.0 + pan))
        voz = (
            0.72 * np.sin(2.0 * math.pi * f * t)
            + 0.16 * np.sin(2.0 * math.pi * 2.0 * f * t + 0.3 * k)
            + 0.12 * np.sin(2.0 * math.pi * 1.003 * f * t)
        )
        senal = (amplitud / total_voces) * envolvente * modulacion * voz
        canal_i[i0:i1] += senal * gi
        canal_d[i0:i1] += senal * gd


def _agregar_pulso(
    canal_i: np.ndarray,
    canal_d: np.ndarray,
    t0: float,
    semi: int,
    dur: float,
    amplitud: float,
    pan: float,
    tasa: int,
) -> None:
    """Superpone una nota pulsada limpia con ataque breve y caída exponencial."""
    i0 = int(round(t0 * tasa))
    n = int(round(dur * tasa))
    if i0 < 0 or i0 >= len(canal_i) or n <= 0:
        return
    i1 = min(i0 + n, len(canal_i))
    t = np.arange(i1 - i0, dtype=np.float64) / tasa
    f = nota_a_hz(semi)
    env = np.minimum(t / 0.012, 1.0) * np.exp(-t * (4.2 / max(dur, 0.15)))
    forma = (
        0.74 * np.sin(2.0 * math.pi * f * t)
        + 0.20 * np.sin(2.0 * math.pi * 2.0 * f * t) * np.exp(-t * 3.8)
        + 0.06 * np.sin(2.0 * math.pi * 3.0 * f * t) * np.exp(-t * 6.0)
    )
    senal = amplitud * env * forma
    pan_ac = float(np.clip(pan, -1.0, 1.0))
    canal_i[i0:i1] += senal * math.sqrt(0.5 * (1.0 - pan_ac))
    canal_d[i0:i1] += senal * math.sqrt(0.5 * (1.0 + pan_ac))


def _agregar_acento_grave(
    canal_i: np.ndarray,
    canal_d: np.ndarray,
    t0: float,
    f_ini: float,
    f_fin: float,
    dur: float,
    amplitud: float,
    tasa: int,
) -> None:
    """Sintetiza un pulso grave suave para marcar transiciones y choques clave."""
    i0 = int(round(t0 * tasa))
    n = int(round(dur * tasa))
    if i0 < 0 or i0 >= len(canal_i) or n <= 0:
        return
    i1 = min(i0 + n, len(canal_i))
    t = np.arange(i1 - i0, dtype=np.float64) / tasa
    freq_t = f_fin + (f_ini - f_fin) * np.exp(-t * 20.0)
    fase = 2.0 * math.pi * np.cumsum(freq_t) / tasa
    env = np.minimum(t / 0.008, 1.0) * np.exp(-t * (4.8 / max(dur, 0.18)))
    pulso = amplitud * env * (0.88 * np.sin(fase) + 0.12 * np.sin(2.0 * fase))
    canal_i[i0:i1] += pulso * 0.7071
    canal_d[i0:i1] += pulso * 0.7071


def sintetizar_pista_cc0(
    duracion_s: float = DURACION_AUDIO_S,
    tasa: int = TASA_MUESTREO,
    rms_objetivo_dbfs: float = -20.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Genera los canales estéreo normalizados (coma flotante en [-1, 1]) sin recorte.

    Calibra la mezcla al nivel medio objetivo (~ -20 dBFS) limitando el pico
    para evitar saturación, con fundido de entrada breve y fundido de salida
    en los últimos 3 s.
    """
    if duracion_s <= 0.0 or tasa < 8000:
        raise ValueError("La duración debe ser positiva y la tasa >= 8000 Hz.")

    total = int(round(duracion_s * tasa))
    canal_i = np.zeros(total, dtype=np.float64)
    canal_d = np.zeros(total, dtype=np.float64)

    # Progresión armónica continua en La menor / Do mayor según los 7 actos.
    acordes = (
        (0.0, 3.4, (-24, -17, -12, -9, -5), 0.24),   # 0-3 s: Gancho
        (3.0, 10.4, (-21, -14, -9, -5, -2), 0.25),   # 3-10 s: Referencia
        (10.0, 20.4, (-24, -17, -12, -5, 0), 0.28),  # 10-20 s: Cambio (1x + primer choque)
        (20.0, 24.4, (-19, -12, -7, -4, 0), 0.26),   # 20-24 s: Núcleo técnico
        (24.0, 30.4, (-22, -15, -10, -7, -2), 0.29), # 24-30 s: Contraste (parte 1)
        (30.0, 36.4, (-20, -13, -8, -5, 0), 0.28),   # 30-36 s: Contraste (parte 2)
        (36.0, 42.3, (-17, -10, -5, 0, 4), 0.30),    # 36-42 s: Veredicto
        (41.8, duracion_s, (-24, -17, -12, -5, 0), 0.22),  # 42-45 s: Tarjeta final
    )
    for t0, t1, notas, amp in acordes:
        _agregar_colchon(canal_i, canal_d, t0, t1, notas, amp, tasa)

    # Pulsos armónicos suaves en Gancho y Referencia (0-10 s).
    motivo_ref = (-12, -5, -2, 0, -5, -2, 3, 0)
    for k in range(20):
        t_nota = 0.35 + k * 0.48
        if t_nota >= 9.9:
            break
        pan = -0.36 + 0.72 * ((k % 4) / 3.0)
        _agregar_pulso(canal_i, canal_d, t_nota, motivo_ref[k % len(motivo_ref)], 0.75, 0.11, pan, tasa)

    # 10-20 s: caída 1x y acento en el primer choque (t = 10,68 s).
    _agregar_acento_grave(canal_i, canal_d, 10.0, 110.0, 52.0, 0.35, 0.18, tasa)
    _agregar_acento_grave(canal_i, canal_d, 10.68, 160.0, 56.0, 0.45, 0.36, tasa)
    for k, semi in enumerate((-5, 0, 3, 7, 12, 7, 3, 0)):
        _agregar_pulso(canal_i, canal_d, 10.72 + k * 1.12, semi, 1.10, 0.12, -0.3 + 0.08 * k, tasa)

    # 20-24 s: arpegio contenido para el núcleo técnico.
    for k, semi in enumerate((-7, -4, 0, 5, 0, -4, -7, -12)):
        _agregar_pulso(canal_i, canal_d, 20.20 + k * 0.46, semi, 0.65, 0.11, (k % 2 - 0.5) * 0.4, tasa)

    # 24-36 s: choques múltiples a x2 y seguimiento armónico.
    for t_choque, amp_c in ((24.0, 0.30), (24.53, 0.25), (24.65, 0.32), (24.82, 0.22), (25.58, 0.28)):
        _agregar_acento_grave(canal_i, canal_d, t_choque, 148.0, 54.0, 0.32, amp_c, tasa)
    motivo_con = (-12, -9, -5, 0, 3, 7, 3, 0)
    for k in range(28):
        t_nota = 24.12 + k * 0.42
        if t_nota >= 35.8:
            break
        pan = 0.45 * math.sin(k * 0.85)
        _agregar_pulso(canal_i, canal_d, t_nota, motivo_con[k % len(motivo_con)], 0.55, 0.11, pan, tasa)

    # 36-42 s: resolución clara del veredicto.
    _agregar_acento_grave(canal_i, canal_d, 36.0, 140.0, 55.0, 0.48, 0.28, tasa)
    for k, semi in enumerate((-12, -5, 0, 4, 7, 12)):
        _agregar_pulso(canal_i, canal_d, 36.25 + k * 0.90, semi, 1.35, 0.12, -0.35 + 0.14 * k, tasa)

    # 42-45 s: cierre suave en tarjeta final.
    for k, semi in enumerate((-12, -5, 0, 7)):
        _agregar_pulso(canal_i, canal_d, 42.10 + k * 0.52, semi, 1.40, 0.10, (k - 1.5) * 0.2, tasa)

    # Fundido de entrada (0,4 s) y de salida en los últimos 3 s (42-45 s).
    n_in = min(total, int(round(0.40 * tasa)))
    n_out = min(total, int(round(3.00 * tasa)))
    canal_i[:n_in] *= np.linspace(0.0, 1.0, n_in)
    canal_d[:n_in] *= np.linspace(0.0, 1.0, n_in)
    canal_i[-n_out:] *= np.linspace(1.0, 0.0, n_out)
    canal_d[-n_out:] *= np.linspace(1.0, 0.0, n_out)

    # Escalado por RMS objetivo (-20 dBFS aprox.) garantizando margen contra recorte.
    rms_actual = math.sqrt(0.5 * float(np.mean(canal_i * canal_i + canal_d * canal_d)))
    rms_deseado = 10.0 ** (rms_objetivo_dbfs / 20.0)
    escala = rms_deseado / max(rms_actual, 1e-12)
    pico = max(float(np.max(np.abs(canal_i))), float(np.max(np.abs(canal_d))), 1e-12)
    if pico * escala > 0.75:
        escala = 0.75 / pico
    return canal_i * escala, canal_d * escala


def generar_wav_cc0(
    ruta_wav: Path,
    duracion_s: float = DURACION_AUDIO_S,
    tasa: int = TASA_MUESTREO,
    rms_objetivo_dbfs: float = -20.0,
) -> Path:
    """Escribe el archivo WAV estéreo PCM de 16 bits CC0 1.0 en ``ruta_wav``."""
    canal_i, canal_d = sintetizar_pista_cc0(duracion_s, tasa, rms_objetivo_dbfs)
    pcm_i = np.clip(np.round(canal_i * 32767.0), -32768, 32767).astype("<i2")
    pcm_d = np.clip(np.round(canal_d * 32767.0), -32768, 32767).astype("<i2")
    intercalado = np.empty(len(pcm_i) * 2, dtype="<i2")
    intercalado[0::2] = pcm_i
    intercalado[1::2] = pcm_d

    ruta_wav = Path(ruta_wav)
    ruta_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(tasa)
        wf.writeframes(intercalado.tobytes())
    return ruta_wav
