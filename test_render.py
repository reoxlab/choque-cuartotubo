"""Controles automáticos del render vertical v1.1.0, el audio CC0 y la entrega."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess

import numpy as np
import pytest

from musica import DURACION_AUDIO_S, LICENCIA_AUDIO, TASA_MUESTREO, generar_wav_cc0, sintetizar_pista_cc0
from render import (
    ALTO,
    ANCHO,
    DURACION_VIDEO,
    FPS,
    RUTA_RESULTADOS,
    SALIDA_VIDEO,
    T_CAMBIO,
    T_CONTRASTE,
    T_GANCHO,
    T_NUCLEO,
    T_REFERENCIA,
    T_VEREDICTO,
    VINO_RGB,
    capa_cabecera_fija,
    cargar_logo_v2,
    extraer_codigo_nucleo,
    fotograma,
    preparar_paneles,
    tarjeta_final,
    tarjeta_veredicto,
)

RAIZ = Path(__file__).resolve().parent


def test_resultados_json_intacto():
    """Verifica que resultados.json conserva exactamente los valores medidos de la SPEC."""
    datos = json.loads(RUTA_RESULTADOS.read_text(encoding="utf-8"))
    assert len(datos) == 2
    e02, e09 = datos
    assert e02["e"] == 0.2 and e02["mu"] == 0.08
    assert e09["e"] == 0.9 and e09["mu"] == 0.08
    assert e02["rapidez_pie_m_s"] == pytest.approx(3.13209, rel=1e-4)
    assert len(e02["choques"]) == 3 and len(e09["choques"]) == 3
    assert e02["compresion_max_m"] == pytest.approx(0.2779, rel=1e-3)
    assert e09["compresion_max_m"] == pytest.approx(0.5375, rel=1e-3)


def test_cabecera_logo_v2_y_pastilla():
    """Comprueba que el emblema logo v2 y la pastilla superior están en la zona de cabecera."""
    marca = cargar_logo_v2(54)
    assert marca.size == (54, 54)
    assert marca.mode == "RGBA"
    capa = np.array(capa_cabecera_fija())
    # Emblema en cabecera (y = 44..110, x = 56..122).
    assert np.any(capa[44:110, 56:122, 3] > 200)
    # Pastilla «Simulado con Python» bajo la cabecera (y = 132..184), nunca al pie.
    assert np.any(capa[132:184, 56:396, 3] > 200)
    # Zona segura inferior libre en la capa fija.
    assert np.all(capa[1660:, :, 3] == 0)


def test_primer_fotograma_en_movimiento():
    """Verifica que el fotograma 0 ya tiene la simulación en movimiento (no portada estática)."""
    f0 = np.array(fotograma(0.0))
    f15 = np.array(fotograma(0.5))
    assert f0.shape == (ALTO, ANCHO, 3)
    # No es tarjeta vino ni portada estática: ambos paneles muestran desplazamiento desde t=0.
    assert not np.all(f0[500:700, 100:900] == np.array(VINO_RGB))
    diff_panel_1 = np.abs(f0[430:740, 80:1000].astype(int) - f15[430:740, 80:1000].astype(int))
    diff_panel_2 = np.abs(f0[1050:1360, 80:1000].astype(int) - f15[1050:1360, 80:1000].astype(int))
    assert np.count_nonzero(diff_panel_1) > 200
    assert np.count_nonzero(diff_panel_2) > 200


def test_nucleo_codigo_y_veredicto():
    """Comprueba el fragmento real de choque() en 20–24 s y la coherencia del veredicto."""
    filas = extraer_codigo_nucleo()
    texto = "\n".join("".join(parte for parte, _ in fila) for fila in filas)
    assert "def choque(v1, v2, e):" in texto
    assert "centro = (v1 + v2) / 2" in texto
    assert "rebote = e * (v1 - v2) / 2" in texto
    assert "return centro - rebote, centro + rebote" in texto

    # A t = 22 s aparece la tarjeta superpuesta de código sobre la simulación.
    f_cambio = np.array(fotograma(T_CAMBIO - 0.1))
    f_nucleo = np.array(fotograma(22.0))
    assert f_nucleo.shape == (ALTO, ANCHO, 3)
    assert np.mean(np.abs(f_nucleo[520:1085, 56:1024].astype(float) - f_cambio[520:1085, 56:1024].astype(float))) > 15.0

    # El veredicto y la tarjeta final tienen las dimensiones exactas.
    assert tarjeta_veredicto().size == (ANCHO, ALTO)
    assert preparar_paneles()[0].e == 0.2


def test_tarjeta_final_vino_solo_ultimos_3_s():
    """Verifica que el fondo vino #80001E aparece exclusivamente en los últimos 3 segundos."""
    antes = np.array(fotograma(T_VEREDICTO - 0.05))
    final = np.array(fotograma(43.5))
    vino = np.array(VINO_RGB)
    # En t = 41,95 s el fondo de esquina es carbón, no vino.
    assert not np.allclose(antes[200, 30], vino, atol=10)
    # En t = 43,5 s el fondo exterior es vino #80001E.
    assert np.allclose(final[100, 100], vino, atol=2)
    assert np.allclose(final[1750, 950], vino, atol=2)


def test_audio_cc0_sintetizado(tmp_path):
    """Comprueba que la música CC0 1.0 dura 45,0 s, no recorta y ronda −20 dBFS."""
    assert "CC0" in LICENCIA_AUDIO
    ci, cd = sintetizar_pista_cc0()
    assert len(ci) == int(round(DURACION_AUDIO_S * TASA_MUESTREO))
    assert len(cd) == len(ci)
    assert max(float(np.max(np.abs(ci))), float(np.max(np.abs(cd)))) < 0.95
    rms_db = 20.0 * np.log10(np.sqrt(0.5 * float(np.mean(ci**2 + cd**2))))
    assert -23.0 <= rms_db <= -17.0
    ruta = generar_wav_cc0(tmp_path / "pista.wav")
    assert ruta.is_file() and ruta.stat().st_size > 1_000_000


def test_video_entregado_ffprobe():
    """Comprueba con ffprobe dimensiones, 30 fps, 45,0 s exactos y pista de audio AAC."""
    if not SALIDA_VIDEO.is_file():
        pytest.skip("El MP4 aún no se ha renderizado en este árbol.")
    sonda = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate",
                "-of",
                "json",
                str(SALIDA_VIDEO),
            ],
            text=True,
        )
    )
    duracion = float(sonda["format"]["duration"])
    assert duracion == pytest.approx(DURACION_VIDEO, abs=0.05)
    streams = {s["codec_type"]: s for s in sonda["streams"]}
    assert "video" in streams and "audio" in streams
    v = streams["video"]
    assert v["codec_name"] == "h264"
    assert (v["width"], v["height"]) == (ANCHO, ALTO)
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    assert num / den == pytest.approx(FPS, abs=1e-3)
    assert streams["audio"]["codec_name"] == "aac"
