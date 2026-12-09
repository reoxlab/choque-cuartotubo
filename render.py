"""Genera los fotogramas y el vídeo vertical v1.1.0 (45,0 s) de Reox Lab."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
import json
from math import cos, pi, sin
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.styles import get_style_by_name

from modelo import B, DT, DURACION, G, K, M, MU, R, RESTITUCIONES, XB, XC, XW, compresion, simular
from musica import generar_wav_cc0

RAIZ = Path(__file__).resolve().parent
SALIDA_VIDEO = RAIZ / "choque-cuartotubo-v110-9x16.mp4"
RUTA_RESULTADOS = RAIZ / "resultados.json"

ANCHO, ALTO, FPS = 1080, 1920, 30
DURACION_VIDEO = 45.0
TOTAL_FOTOGRAMAS = int(round(DURACION_VIDEO * FPS))

# Fronteras temporales del esqueleto maestro (en segundos).
T_GANCHO = 3.0
T_REFERENCIA = 10.0
T_CAMBIO = 20.0
T_NUCLEO = 24.0
T_CONTRASTE = 36.0
T_VEREDICTO = 42.0

# Paleta institucional Reox Lab.
CARBON = "#131315"
CARBON_RGB = (19, 19, 21)
VINO = "#80001E"
VINO_RGB = (128, 0, 30)
ORO = "#CCA757"
ORO_RGB = (204, 167, 87)
BLANCO = "#FFFFFF"
BLANCO_RGB = (255, 255, 255)
MARFIL = "#F7F2EA"
GRIS = "#BDB8B3"
PANEL = "#1F1E22"
BORDE_PANEL = "#3D383B"
PASTILLA_FONDO = (32, 24, 28, 240)

RUTAS_MONTSERRAT = (
    Path(os.environ.get("MONTSERRAT", "~/.fonts/Montserrat-Variable.ttf")).expanduser(),
    Path.home() / ".fonts/Montserrat-Variable.ttf",
    Path("/home/rixuko/.fonts/Montserrat-Variable.ttf"),
)
RUTAS_LOGO_V2 = (
    Path("/home/rixuko/logo-v2.png"),
    Path.home() / "logo-v2.png",
    RAIZ / "assets/logo-v2.png",
)
DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
DEJAVU_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


@dataclass(frozen=True)
class PanelDatos:
    """Agrupa las muestras simuladas y los datos medidos leídos de resultados.json."""

    e: float
    rapidez_pie: float
    choques: tuple
    datos: np.ndarray
    energia_final: float
    compresion_max: float
    instante_pico_comp: float
    instante_pie: float


@lru_cache(maxsize=64)
def fuente(tamano: int, matematica: bool = False, peso: int = 600, mono: bool = False) -> ImageFont.FreeTypeFont:
    """Devuelve Montserrat variable (o DejaVu para fórmulas/código) en píxeles."""
    if mono:
        return ImageFont.truetype(DEJAVU_MONO_BOLD, tamano)
    if matematica:
        return ImageFont.truetype(DEJAVU, tamano)
    ruta = next((p for p in RUTAS_MONTSERRAT if p.is_file()), None)
    if ruta is None:
        raise FileNotFoundError(f"No se encontró Montserrat en {RUTAS_MONTSERRAT}")
    f = ImageFont.truetype(str(ruta), tamano)
    axes = f.get_variation_axes()
    f.set_variation_by_axes([peso if eje["name"] == b"Weight" else eje["default"] for eje in axes])
    return f


def linea(
    d: ImageDraw.ImageDraw,
    x: float,
    y: float,
    mensaje: str,
    tamano: int = 38,
    color: str | tuple = BLANCO,
    matematica: bool = False,
    centrada: bool = False,
    peso: int = 600,
    anchor: str | None = None,
    mono: bool = False,
) -> None:
    """Dibuja una línea de texto tipográfico sobre el contexto ``d``."""
    anclaje = anchor or ("mt" if centrada else "lt")
    d.text((x, y), mensaje, fill=color, font=fuente(tamano, matematica, peso, mono), anchor=anclaje)


def numero(x: float, decimales: int = 2) -> str:
    """Formatea ``x`` en español con coma decimal y signo menos tipográfico."""
    x = 0.0 if abs(x) < 0.5 * 10 ** (-decimales) else x
    return f"{x:.{decimales}f}".replace(".", ",").replace("-", "−")


@lru_cache(maxsize=4)
def cargar_logo_v2(tamano: int) -> Image.Image:
    """Carga ``logo-v2.png``, recorta el emblema R dorado y vuelve transparente el fondo."""
    ruta = next((p for p in RUTAS_LOGO_V2 if p.is_file()), None)
    if ruta is None:
        raise FileNotFoundError(f"No se encontró logo-v2.png en {RUTAS_LOGO_V2}")
    imagen = Image.open(ruta).convert("RGB").crop((270, 260, 1340, 1340))
    if tamano <= 80:
        imagen = imagen.filter(ImageFilter.MaxFilter(5))
    imagen = imagen.resize((tamano, tamano), Image.Resampling.LANCZOS)
    bruto = np.array(imagen)
    alfa = np.clip((bruto[:, :, 1].astype(np.float32) - 27.0) / 38.0, 0.0, 1.0)
    realzado = np.array(ImageEnhance.Brightness(imagen).enhance(1.20))
    rgba = np.dstack((realzado, (alfa * 255).astype(np.uint8)))
    return Image.fromarray(rgba, mode="RGBA")


@lru_cache(maxsize=1)
def cargar_resultados() -> list[dict]:
    """Lee los resultados medidos y verificados de ``resultados.json`` sin modificarlos."""
    return json.loads(RUTA_RESULTADOS.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def preparar_paneles() -> tuple[PanelDatos, ...]:
    """Construye los paneles desde ``resultados.json`` y la trayectoria determinista."""
    medidos = cargar_resultados()
    paneles = []
    for item in medidos:
        e = float(item["e"])
        datos, eventos, _ = simular(e)
        idx_pie = int(np.argmax(datos[:, 0] >= 0.0))
        idx_pico = int(np.argmax(datos[:, 2]))
        paneles.append(
            PanelDatos(
                e=e,
                rapidez_pie=float(item["rapidez_pie_m_s"]),
                choques=tuple(eventos),
                datos=datos,
                energia_final=float(item["energia_final_J"]),
                compresion_max=float(item["compresion_max_m"]),
                instante_pico_comp=idx_pico * DT,
                instante_pie=idx_pie * DT,
            )
        )
    return tuple(paneles)


@lru_cache(maxsize=1)
def extraer_codigo_nucleo() -> list[list[tuple[str, tuple[int, int, int]]]]:
    """Extrae las líneas reales de ``choque`` en ``modelo.py`` con resaltado Monokai."""
    lineas = (RAIZ / "modelo.py").read_text(encoding="utf-8").splitlines()
    inicio = next(i for i, text in enumerate(lineas) if text.startswith("def choque("))
    bloque = [lineas[inicio]]
    en_docstring = False
    for text in lineas[inicio + 1 :]:
        if text and not text.startswith(" "):
            break
        limpia = text.strip()
        if limpia.startswith('"""'):
            en_docstring = not (en_docstring or limpia.count('"""') >= 2)
            continue
        if en_docstring or not limpia:
            continue
        bloque.append(text)
        if len(bloque) == 6:
            break

    estilo = get_style_by_name("monokai")
    filas: list[list[tuple[str, tuple[int, int, int]]]] = [[]]
    for token, valor in lex("\n".join(bloque), PythonLexer()):
        color_hex = estilo.style_for_token(token)["color"]
        rgb = tuple(int(color_hex[k : k + 2], 16) for k in (0, 2, 4)) if color_hex else (247, 242, 234)
        for idx, parte in enumerate(valor.split("\n")):
            if idx:
                filas.append([])
            if parte:
                filas[-1].append((parte, rgb))
    return filas[:-1] if filas and not filas[-1] else filas


@lru_cache(maxsize=1)
def capa_cabecera_fija() -> Image.Image:
    """Construye la capa fija RGBA (0–42 s): logo v2, REOX LAB y pastilla superior."""
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa, "RGBA")
    d.rectangle((0, 0, ANCHO, 12), fill=VINO_RGB + (255,))
    # Emblema logo v2 en cabecera (y = 44..110).
    d.rounded_rectangle((56, 44, 122, 110), radius=15, fill=(36, 8, 18, 255), outline=ORO_RGB + (255,), width=2)
    marca = cargar_logo_v2(54)
    capa.paste(marca, (62, 50), marca)
    linea(d, 138, 77, "REOX LAB", 36, ORO_RGB + (255,), peso=750, anchor="lm")
    linea(d, 358, 78, "/  CUARTO DE TUBO", 22, (189, 184, 179, 255), peso=500, anchor="lm")
    # Pastilla fija «Simulado con Python» bajo la cabecera (y = 132..184).
    d.rounded_rectangle((56, 132, 396, 184), radius=26, fill=PASTILLA_FONDO, outline=ORO_RGB + (255,), width=2)
    linea(d, 226, 158, "Simulado con Python", 22, (247, 242, 234, 255), peso=600, anchor="mm")
    return capa


def base_escena(titulo: str, subtitulo: str, tamano_titulo: int = 48, color_sub: str = ORO) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Crea el lienzo 9:16 con cabecera fija (logo v2 + pastilla) y título de escena."""
    lienzo = Image.new("RGBA", (ANCHO, ALTO), CARBON_RGB + (255,))
    lienzo = Image.alpha_composite(lienzo, capa_cabecera_fija())
    d = ImageDraw.Draw(lienzo, "RGBA")
    linea(d, 540, 248, titulo, tamano_titulo, BLANCO, peso=780, anchor="mm")
    linea(d, 540, 308, subtitulo, 27, color_sub, peso=600, anchor="mm")
    return lienzo, d


def _dibujar_flecha_h(d: ImageDraw.ImageDraw, x0: float, x1: float, y: float, color: str, ancho: int = 3) -> None:
    """Dibuja una flecha horizontal entre ``x0`` y ``x1`` para indicar cotas o sentido."""
    d.line((x0, y, x1, y), fill=color, width=ancho)
    signo = 1 if x1 >= x0 else -1
    d.polygon([(x1, y), (x1 - signo * 11, y - 6), (x1 - signo * 11, y + 6)], fill=color)


def pista(
    imagen: Image.Image,
    d: ImageDraw.ImageDraw,
    suelo: int,
    q1: float,
    q2: float,
    v1: float = 0.0,
    v2: float = 0.0,
    impacto: bool = False,
    marca_pie: bool = False,
    marca_comp: float | None = None,
    cota_modo: str | None = None,
) -> None:
    """Dibuja el cuarto de tubo, suelo, resorte, pared, bloques y marcas físicas."""
    escala, origen = 286.0, 246.0
    curva = [
        (origen - escala * R * sin(pi * i / 120), suelo - escala * R * (1 - cos(pi * i / 120)))
        for i in range(60, -1, -1)
    ]
    pared = origen + escala * XW
    d.line(curva + [(pared, suelo)], fill="#ACA6A2", width=6)
    d.line((pared, suelo - 150, pared, suelo + 4), fill=GRIS, width=7)
    for h in range(12, 144, 24):
        d.line((pared, suelo - h, pared + 18, suelo - h - 13), fill="#69615C", width=3)

    # Marca del origen x = 0 (pie del tubo) y del inicio del resorte x_C = 1,80 m.
    d.line((origen, suelo + 6, origen, suelo + 18), fill="#7A736E", width=3)
    d.line((origen + escala * XC, suelo + 6, origen + escala * XC, suelo + 20), fill=ORO, width=4)

    contacto = origen + escala * max(XC, q2 + B / 2)
    y_bloque = suelo - escala * B / 2
    muelle = [(contacto, y_bloque)]
    for i in range(1, 17):
        muelle.append((contacto + (pared - contacto) * i / 17, y_bloque + (11 if i % 2 else -11)))
    d.line(muelle + [(pared, y_bloque)], fill=ORO, width=4)

    # Marca opcional de compresión máxima alcanzada en Contraste.
    if marca_comp is not None and marca_comp > 0.02:
        x_max = origen + escala * (XC + marca_comp)
        d.line((x_max, suelo - 74, x_max, suelo + 18), fill=ORO, width=2)
        linea(d, x_max, suelo - 92, f"máx {numero(marca_comp)} m", 20, ORO, peso=600, anchor="mm")

    lado = int(round(escala * B))
    for i, (q, vel) in enumerate(((q1, v1), (q2, v2)), 1):
        x, altura, angulo = q, 0.0, 0.0
        if i == 1 and q < 0.0:
            angulo = q / R
            x, altura = R * sin(angulo), R * (1.0 - cos(angulo))
        bloque = Image.new("RGBA", (lado, lado), "#DEDAD4" if i == 1 else "#AAA6A4")
        db = ImageDraw.Draw(bloque)
        db.rectangle((0, 0, lado - 1, lado - 1), outline="#2A2729", width=2)
        linea(db, lado / 2, lado / 2, str(i), 28, CARBON, peso=750, anchor="mm")
        px = origen + escala * x - lado * sin(angulo) / 2
        py = suelo - escala * altura - lado * cos(angulo) / 2
        if angulo:
            bloque = bloque.rotate(-angulo * 180 / pi, expand=True, resample=Image.Resampling.BICUBIC)
        imagen.paste(bloque, (round(px - bloque.width / 2), round(py - bloque.height / 2)), bloque)

        # Flecha de sentido de movimiento cuando la velocidad es apreciable.
        if abs(vel) >= 0.12 and q >= -0.02:
            signo = 1.0 if vel > 0 else -1.0
            largo = min(64.0, 22.0 + 14.0 * abs(vel))
            cx = px
            cy = py - lado * 0.78
            _dibujar_flecha_h(d, cx - signo * 8, cx + signo * largo, cy, ORO if i == 2 else MARFIL, 3)

    if impacto:
        x_imp = origen + escala * (q2 - B / 2)
        d.arc((x_imp - 44, y_bloque - 44, x_imp + 44, y_bloque + 44), 210, 330, fill=ORO, width=5)

    if marca_pie:
        d.rounded_rectangle((origen - 98, suelo + 24, origen + 98, suelo + 64), radius=14,
                              fill=(42, 14, 24, 240), outline=ORO, width=2)
        linea(d, origen, suelo + 44, "3,13 m/s al pie", 21, ORO, peso=700, anchor="mm")

    if cota_modo == "tubo_masas":
        # Cota de R = h = 0,50 m y masa m = 1,0 kg sin tocar el bloque 1.
        x_arc = origen - escala * R
        d.line((x_arc - 24, suelo - escala * R, x_arc - 24, suelo), fill=ORO, width=3)
        d.line((x_arc - 32, suelo - escala * R, x_arc - 16, suelo - escala * R), fill=ORO, width=3)
        d.line((x_arc - 32, suelo, x_arc - 16, suelo), fill=ORO, width=3)
        linea(d, x_arc - 6, suelo - escala * R - 54, "R = h = 0,50 m", 23, ORO, peso=700, anchor="lm")
        linea(d, origen + escala * XB, y_bloque - 56, "m = 1,0 kg c/u", 23, MARFIL, peso=650, anchor="mm")
    elif cota_modo == "resorte":
        x_b = origen + escala * XB
        linea(d, x_b, suelo + 32, "x = 1,00 m", 22, MARFIL, peso=650, anchor="mm")
        linea(d, (contacto + pared) / 2, y_bloque - 42, "k = 20 N/m", 23, ORO, peso=700, anchor="mm")
        linea(d, pared - 6, suelo + 32, "x = 2,60 m", 22, GRIS, peso=600, anchor="rm")
    elif cota_modo == "friccion":
        d.line((origen, suelo + 8, pared, suelo + 8), fill=ORO, width=4)
        linea(d, (origen + pared) / 2, suelo + 36, "Suelo con fricción  μ = 0,08", 24, ORO, peso=700, anchor="mm")


def dibujar_panel(
    imagen: Image.Image,
    d: ImageDraw.ImageDraw,
    y0: int,
    p: PanelDatos,
    t_sim: float,
    *,
    modo: str,
    cota_modo: str | None = None,
) -> None:
    """Dibuja un panel completo (590 px de alto) para ``e = 0,2`` o ``e = 0,9``."""
    d.rounded_rectangle((52, y0, 1028, y0 + 590), radius=28, fill=PANEL, outline=BORDE_PANEL, width=2)
    linea(d, 90, y0 + 26, f"e = {numero(p.e, 1)}", 50, ORO, peso=760, anchor="lt")

    idx = min(len(p.datos) - 1, max(0, int(round(t_sim / DT))))
    x1, v1, x2, v2, ec, etot = p.datos[idx]
    n_choques = bisect_right([c.tiempo for c in p.choques], t_sim + 1e-9)

    primer_contacto = p.choques[0].tiempo
    congelado_primer = modo == "cambio" and t_sim >= primer_contacto - 1e-6
    if congelado_primer:
        v1, v2 = p.choques[0].despues
        ec = p.choques[0].energia_despues
        impacto = True
    else:
        impacto = bool(n_choques and 0.0 <= (t_sim - p.choques[n_choques - 1].tiempo) < 0.11)

    if modo == "gancho":
        linea(d, 988, y0 + 48, "Bloque 1 en caída", 26, GRIS, peso=550, anchor="rm")
    elif modo == "referencia":
        linea(d, 988, y0 + 48, "Configuración inicial", 26, GRIS, peso=550, anchor="rm")
    elif modo == "cambio":
        badge_txt = "Primer choque" if congelado_primer else "Descenso 1×"
        linea(d, 988, y0 + 48, badge_txt, 26, ORO if congelado_primer else GRIS, peso=650, anchor="rm")
    elif modo == "contraste":
        linea(d, 988, y0 + 48, f"Choques  {n_choques}", 34, ORO, peso=750, anchor="rm")

    marca_pie = modo == "cambio" and t_sim >= p.instante_pie
    marca_comp = p.compresion_max if (modo == "contraste" and t_sim >= p.instante_pico_comp) else None
    pista(
        imagen,
        d,
        y0 + 308,
        x1,
        x2,
        v1=v1,
        v2=v2,
        impacto=impacto,
        marca_pie=marca_pie,
        marca_comp=marca_comp,
        cota_modo=cota_modo,
    )

    d.line((88, y0 + 392, 992, y0 + 392), fill="#4E4642", width=2)
    if modo == "gancho":
        linea(d, 90, y0 + 444, "Bloque 2 en reposo al frente del resorte", 30, MARFIL, peso=600, anchor="lt")
        linea(d, 90, y0 + 502, "Misma altura de partida, distinto rebote", 26, GRIS, peso=500, anchor="lt")
    elif modo == "referencia":
        if cota_modo == "tubo_masas":
            linea(d, 90, y0 + 444, "Masas iguales: m = 1,0 kg   ·   Tubo liso R = h = 0,50 m", 29, MARFIL, peso=620, anchor="lt")
            linea(d, 90, y0 + 502, "El bloque 1 parte desde lo alto sin velocidad inicial", 25, GRIS, peso=500, anchor="lt")
        elif cota_modo == "resorte":
            linea(d, 90, y0 + 444, "Bloque 2 en x = 1,00 m   ·   Resorte k = 20 N/m a x = 2,60 m", 28, MARFIL, peso=620, anchor="lt")
            linea(d, 90, y0 + 502, "Longitud natural 0,80 m (compresión desde x = 1,80 m)", 25, GRIS, peso=500, anchor="lt")
        else:
            linea(d, 90, y0 + 444, "Suelo horizontal con fricción de Coulomb μ = 0,08", 29, MARFIL, peso=620, anchor="lt")
            linea(d, 90, y0 + 502, "Se comparan dos restituciones en paralelo", 25, GRIS, peso=500, anchor="lt")
    elif modo == "cambio":
        linea(d, 90, y0 + 432, f"v₁  {numero(v1)} m/s", 40, BLANCO, peso=700, anchor="lt")
        linea(d, 540, y0 + 432, f"v₂  {numero(v2)} m/s", 40, BLANCO, peso=700, anchor="lt")
        linea(d, 90, y0 + 504, f"Energía cinética  {numero(ec)} J", 33, ORO if congelado_primer else GRIS, peso=650, anchor="lt")
    elif modo == "contraste":
        linea(d, 90, y0 + 432, f"v₁  {numero(v1)} m/s", 40, BLANCO, peso=700, anchor="lt")
        linea(d, 540, y0 + 432, f"v₂  {numero(v2)} m/s", 40, BLANCO, peso=700, anchor="lt")
        linea(d, 90, y0 + 504, f"Energía total  {numero(etot)} J", 33, GRIS, peso=650, anchor="lt")
        if p.e > 0.5 and x1 < -0.02 and n_choques >= 2:
            linea(d, 988, y0 + 520, "Bloque 1 vuelve al tubo", 26, ORO, peso=700, anchor="rm")
        elif p.e < 0.5 and n_choques >= 1:
            linea(d, 988, y0 + 520, "Avanzan juntas a la derecha" if v1 > 0.05 else "Permanece en el suelo", 25, GRIS, peso=550, anchor="rm")


def _dibujar_nucleo_codigo(imagen: Image.Image) -> Image.Image:
    """Superpone la tarjeta fija de código real (``modelo.py``, ``choque``) sobre los paneles."""
    oscuro = Image.new("RGBA", (ANCHO, ALTO), (12, 12, 14, 155))
    imagen = Image.alpha_composite(imagen, oscuro)
    d = ImageDraw.Draw(imagen, "RGBA")

    x0, y0, x1, y1 = 56, 520, 1024, 1085
    d.rounded_rectangle((x0, y0, x1, y1), radius=28, fill=(18, 17, 22, 248), outline=ORO_RGB + (255,), width=3)
    d.rounded_rectangle((x0, y0, x1, y0 + 68), radius=28, fill=(56, 22, 32, 255))
    d.rectangle((x0, y0 + 38, x1, y0 + 68), fill=(56, 22, 32, 255))
    linea(d, x0 + 30, y0 + 34, "modelo.py  ·  choque(v1, v2, e)", 24, ORO, peso=700, anchor="lm", mono=True)

    mono = fuente(28, mono=True)
    for i, fila in enumerate(extraer_codigo_nucleo()):
        y_linea = y0 + 132 + i * 64
        x_cur = float(x0 + 32)
        for parte, rgb in fila:
            d.text((x_cur, y_linea), parte, font=mono, fill=rgb + (255,), anchor="lm")
            x_cur += mono.getlength(parte)

    d.line((x0 + 28, y1 - 122, x1 - 28, y1 - 122), fill=(84, 72, 78, 255), width=2)
    linea(d, 540, y1 - 78, "Conserva el momento e invierte la velocidad relativa", 25, BLANCO, peso=620, anchor="mm")
    linea(d, 540, y1 - 36, "Código completo en el repositorio (enlace en descripción)", 22, GRIS, peso=500, anchor="mm")
    return imagen


@lru_cache(maxsize=1)
def tarjeta_veredicto() -> Image.Image:
    """Construye la escena de veredicto (36–42 s) usando los números de ``resultados.json``."""
    paneles = preparar_paneles()
    lienzo, d = base_escena("El reparto de velocidad", "Resultados medidos en 15 s (μ = 0,08)", tamano_titulo=54)

    # Tarjeta destacada: rapidez al pie del tubo.
    d.rounded_rectangle((56, 360, 1024, 480), radius=24, fill=(44, 14, 24, 245), outline=ORO, width=2)
    linea(d, 96, 420, "Rapidez al pie del tubo", 30, MARFIL, peso=620, anchor="lm")
    linea(d, 984, 420, f"{numero(paneles[0].rapidez_pie)} m/s", 54, ORO, peso=780, anchor="rm")

    for y0, p in zip((512, 1022), paneles):
        borde = ORO if p.e > 0.5 else BORDE_PANEL
        d.rounded_rectangle((56, y0, 1024, y0 + 476), radius=28, fill=PANEL, outline=borde, width=2)
        linea(d, 96, y0 + 34, f"e = {numero(p.e, 1)}", 54, ORO, peso=780, anchor="lt")
        d.rounded_rectangle((670, y0 + 36, 984, y0 + 92), radius=22, fill=(32, 24, 28, 255), outline=ORO, width=2)
        linea(d, 827, y0 + 64, f"{len(p.choques)} choques en {DURACION} s", 26, BLANCO, peso=680, anchor="mm")

        v1, v2 = p.choques[0].despues
        linea(d, 96, y0 + 128, "Tras el primer choque", 27, GRIS, peso=550, anchor="lt")
        linea(d, 96, y0 + 178, f"v₁  {numero(v1)} m/s", 46, BLANCO, peso=760, anchor="lt")
        linea(d, 540, y0 + 178, f"v₂  {numero(v2)} m/s", 46, BLANCO, peso=760, anchor="lt")

        d.line((96, y0 + 272, 984, y0 + 272), fill="#4E4642", width=2)
        linea(d, 96, y0 + 306, "Compresión máxima del resorte", 28, GRIS, peso=550, anchor="lt")
        linea(d, 984, y0 + 302, f"{numero(p.compresion_max)} m", 44, ORO, peso=780, anchor="rt")

        nota = (
            f"Bloque 1 vuelve al tubo tras 2.º choque  ·  {numero(p.energia_final)} J al final"
            if p.e > 0.5
            else f"Ambas masas avanzan juntas  ·  {numero(p.energia_final)} J al final"
        )
        linea(d, 96, y0 + 394, nota, 26, MARFIL, peso=550, anchor="lt")

    return lienzo.convert("RGB")


@lru_cache(maxsize=1)
def tarjeta_final() -> Image.Image:
    """Genera la tarjeta final única (42–45 s) en fondo vino #80001E, oro y blanco."""
    im = Image.new("RGB", (ANCHO, ALTO), VINO_RGB)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((52, 240, 1028, 1540), radius=46, fill=VINO_RGB, outline=ORO, width=4)
    marca = cargar_logo_v2(220)
    im.paste(marca, ((ANCHO - marca.width) // 2, 355), marca)
    linea(d, 540, 685, "¡Suscríbete!", 68, ORO, peso=780, anchor="mm")
    linea(d, 540, 860, "Ciencia y tecnología", 62, BLANCO, peso=760, anchor="mm")
    linea(d, 540, 952, "sin humo", 68, BLANCO, peso=780, anchor="mm")
    linea(d, 540, 1185, "@reoxlab", 56, ORO, peso=760, anchor="mm")
    return im


def fotograma(t: float) -> Image.Image:
    """Devuelve el fotograma RGB 1080×1920 correspondiente al instante de vídeo ``t`` en s."""
    if t >= T_VEREDICTO:
        return tarjeta_final().copy()
    if t >= T_CONTRASTE:
        return tarjeta_veredicto().copy()

    paneles = preparar_paneles()
    primer_contacto = paneles[0].choques[0].tiempo

    if t < T_GANCHO:
        # 0-3 s: bloque 1 ya en movimiento bajando por el cuarto de tubo desde el fotograma 0.
        t_sim = 0.16 + 0.082 * t
        lienzo, d = base_escena("¿Rebota o se queda?", "Dos masas iguales  ·  e = 0,2 frente a e = 0,9", tamano_titulo=64)
        for y0, p in zip((355, 975), paneles):
            dibujar_panel(lienzo, d, y0, p, t_sim, modo="gancho")
        linea(d, 540, 1606, "Misma caída inicial, distinto coeficiente de restitución", 25, GRIS, peso=550, anchor="mm")
        return lienzo.convert("RGB")

    if t < T_REFERENCIA:
        # 3-10 s: referencia del montaje experimental con cotas claras por plano.
        if t < 5.33:
            cota, sub = "tubo_masas", "Masas iguales m = 1,0 kg  ·  Tubo R = h = 0,50 m"
        elif t < 7.67:
            cota, sub = "resorte", "Bloque 2 en x = 1,00 m  ·  Resorte k = 20 N/m (pared x = 2,60 m)"
        else:
            cota, sub = "friccion", "Suelo horizontal con fricción μ = 0,08"
        lienzo, d = base_escena("El montaje experimental", sub, tamano_titulo=48)
        for y0, p in zip((355, 975), paneles):
            dibujar_panel(lienzo, d, y0, p, 0.0, modo="referencia", cota_modo=cota)
        linea(d, 540, 1606, "Parámetros idénticos en ambos paneles salvo la restitución e", 25, GRIS, peso=550, anchor="mm")
        return lienzo.convert("RGB")

    if t < T_CAMBIO:
        # 10-20 s: descenso a velocidad real 1x hasta el primer choque (t ≈ 0,68 s).
        t_sim = min(primer_contacto, t - T_GANCHO - 7.0)  # t - 10.0
        en_choque = t_sim >= primer_contacto - 1e-6
        estado_txt = f"Primer choque  ·  t = {numero(primer_contacto)} s" if en_choque else f"Velocidad 1×  ·  t = {numero(t_sim)} s"
        lienzo, d = base_escena("Descenso y primer choque", estado_txt, tamano_titulo=48)
        for y0, p in zip((355, 975), paneles):
            dibujar_panel(lienzo, d, y0, p, t_sim, modo="cambio")
        pie_txt = (
            "Al pie del tubo alcanza 3,13 m/s antes de chocar"
            if en_choque or t_sim >= paneles[0].instante_pie
            else "El bloque 1 acelera sin fricción por el cuarto de tubo"
        )
        linea(d, 540, 1606, pie_txt, 25, ORO if en_choque else GRIS, peso=600, anchor="mm")
        return lienzo.convert("RGB")

    if t < T_NUCLEO:
        # 20-24 s: fragmento fijo del código real (modelo.py, choque) sobre la simulación.
        lienzo, d = base_escena("La regla del choque en Python", "Función choque() real en modelo.py", tamano_titulo=46)
        for y0, p in zip((355, 975), paneles):
            dibujar_panel(lienzo, d, y0, p, primer_contacto, modo="cambio")
        lienzo = _dibujar_nucleo_codigo(lienzo)
        return lienzo.convert("RGB")

    # 24-36 s: choques múltiples a x2 con contador de choques y energía total en vivo.
    t_sim = min(float(DURACION), primer_contacto + 2.0 * (t - T_NUCLEO))
    if t < 28.0:
        nota_sub = f"Velocidad ×2  ·  t = {numero(t_sim)} s  ·  Reparto tras el 1.er choque"
    elif t < 32.0:
        nota_sub = f"Velocidad ×2  ·  t = {numero(t_sim)} s  ·  Con e = 0,9 vuelve al tubo"
    else:
        nota_sub = f"Velocidad ×2  ·  t = {numero(t_sim)} s  ·  Fin a los 15 s (0,00 J)"
    lienzo, d = base_escena("Choques múltiples a ×2", nota_sub, tamano_titulo=48)
    for y0, p in zip((355, 975), paneles):
        dibujar_panel(lienzo, d, y0, p, t_sim, modo="contraste")
    linea(d, 540, 1606, "3 choques por panel: la fricción detiene ambos sistemas", 25, GRIS, peso=550, anchor="mm")
    return lienzo.convert("RGB")


def exportar(salida: Path = SALIDA_VIDEO) -> Path:
    """Renderiza los 1 350 fotogramas y multiplexa H.264 + audio CC0 1.0 en ``salida``."""
    preparar_paneles()
    temporal = salida.with_suffix(".tmp.mp4")

    with TemporaryDirectory() as tmpdir:
        ruta_wav = generar_wav_cc0(Path(tmpdir) / "musica_cc0.wav", duracion_s=DURACION_VIDEO)
        orden = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{ANCHO}x{ALTO}", "-framerate", str(FPS), "-i", "pipe:0",
            "-i", str(ruta_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "4", "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-t", f"{DURACION_VIDEO:.1f}", "-movflags", "+faststart",
            str(temporal),
        ]
        # Cachear fotogramas estáticos repetidos para acelerar el renderizado.
        cache_nucleo = None
        cache_veredicto = tarjeta_veredicto().tobytes()
        cache_final = tarjeta_final().tobytes()
        cache_pausa_cambio = None
        cache_fin_contraste = None
        paneles = preparar_paneles()
        primer_contacto = paneles[0].choques[0].tiempo

        with subprocess.Popen(orden, stdin=subprocess.PIPE) as proceso:
            assert proceso.stdin is not None
            with proceso.stdin as flujo:
                for i in range(TOTAL_FOTOGRAMAS):
                    t = i / FPS
                    if t >= T_VEREDICTO:
                        flujo.write(cache_final)
                    elif t >= T_CONTRASTE:
                        flujo.write(cache_veredicto)
                    elif T_CAMBIO <= t < T_NUCLEO:
                        if cache_nucleo is None:
                            cache_nucleo = fotograma(t).tobytes()
                        flujo.write(cache_nucleo)
                    elif T_REFERENCIA <= t < T_CAMBIO and (t - T_REFERENCIA) >= primer_contacto:
                        if cache_pausa_cambio is None:
                            cache_pausa_cambio = fotograma(t).tobytes()
                        flujo.write(cache_pausa_cambio)
                    elif T_NUCLEO <= t < T_CONTRASTE and (primer_contacto + 2.0 * (t - T_NUCLEO)) >= DURACION and t >= 32.0:
                        if cache_fin_contraste is None:
                            cache_fin_contraste = fotograma(t).tobytes()
                        flujo.write(cache_fin_contraste)
                    else:
                        flujo.write(fotograma(t).tobytes())
            if proceso.wait():
                raise RuntimeError("Falló la codificación de FFmpeg.")

    temporal.replace(salida)
    return salida


if __name__ == "__main__":
    exportar()
