"""Genera las tarjetas y las escenas verticales de Reox Lab en Magi."""

from bisect import bisect_right
from dataclasses import asdict
from functools import lru_cache
import json
from math import cos, pi, sin
import os
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from modelo import B, DT, DURACION, K, M, MU, R, RESTITUCIONES, XC, XW, compresion, simular

RAIZ = Path(__file__).resolve().parent
CARBON, VINO, ORO = "#131315", "#80001E", "#CCA757"
BLANCO, GRIS, PANEL = "#F7F2EA", "#BDb8b3", "#222124"
ANCHO, ALTO, FPS = 1080, 1920, 30
MONT = Path(os.environ.get("MONTSERRAT", "~/.fonts/Montserrat-Variable.ttf")).expanduser()
DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


@lru_cache
def fuente(tamano, matematica):
    """Devuelve una fuente en píxeles y selecciona DejaVu para fórmulas."""
    if matematica:
        return ImageFont.truetype(DEJAVU, tamano)
    f = ImageFont.truetype(str(MONT), tamano)
    f.set_variation_by_name("SemiBold")
    return f


def linea(d, x, y, mensaje, tamano=38, color=BLANCO, matematica=False, centrada=False):
    """Escribe un renglón en píxeles sobre d y devuelve None."""
    d.text((x, y), mensaje, fill=color, font=fuente(tamano, matematica),
           anchor="mt" if centrada else "lt")


def numero(x, decimales=2):
    """Devuelve x con coma decimal y el número de decimales solicitado."""
    x = 0.0 if abs(x) < 0.5 * 10**(-decimales) else x
    return f"{x:.{decimales}f}".replace(".", ",").replace("-", "−")


def onda(d, x, y, ancho, amplitud):
    """Dibuja el símbolo v6 con centro vertical y y amplitud en píxeles."""
    puntos = [(x + i, y + amplitud * sin(4 * pi * i / ancho))
              for i in range(ancho + 1)]
    d.line(puntos, fill=ORO, width=7)


def base(etiqueta):
    """Devuelve el lienzo y su contexto de dibujo con la cabecera indicada."""
    im = Image.new("RGB", (ANCHO, ALTO), CARBON)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, ANCHO, 20), fill=VINO)
    onda(d, 82, 140, 88, 13)
    linea(d, 196, 117, "REOX LAB", 42, ORO)
    linea(d, 82, 224, etiqueta, 35, GRIS)
    d.line((82, 1690, 998, 1690), fill="#514a43", width=2)
    linea(d, 82, 1730, "Simulado con Python", 34, GRIS)
    return im, d


def pista(d, suelo, q1, q2, impacto=False):
    """Dibuja arco, suelo, resorte y bloques en el lienzo d.

    suelo es la altura en píxeles. q1 y q2 están en metros de trayectoria.
    impacto activa el halo del contacto. No devuelve un valor.
    """
    escala, origen = 282, 247
    curva = [(origen - escala * R * sin(pi * i / 120),
              suelo - escala * R * (1 - cos(pi * i / 120))) for i in range(60, -1, -1)]
    pared = origen + escala * XW
    d.line(curva + [(pared, suelo)], fill="#a6a09d", width=6)
    d.line((pared, suelo - 145, pared, suelo + 4), fill=GRIS, width=7)
    for h in range(12, 140, 24):
        d.line((pared, suelo-h, pared+18, suelo-h-13), fill="#655d59", width=3)
    contacto = origen + escala * max(XC, q2 + B / 2)
    y = suelo - escala * B / 2
    muelle = [(contacto, y)]
    for i in range(1, 17):
        muelle.append((contacto + (pared-contacto)*i/17, y + (11 if i % 2 else -11)))
    d.line(muelle + [(pared, y)], fill=ORO, width=4)
    d.line((origen+escala*XC, suelo+6, origen+escala*XC, suelo+18), fill=ORO, width=4)
    lado = int(escala * B)
    for i, q in enumerate((q1, q2), 1):
        x, altura, angulo = q, 0, 0
        if i == 1 and q < 0:
            angulo = q / R
            x, altura = R * sin(angulo), R * (1 - cos(angulo))
        bloque = Image.new("RGBA", (lado, lado), "#D3D0CB" if i == 1 else "#A5A2A1")
        linea(ImageDraw.Draw(bloque), lado/2, 12, str(i), 29, CARBON, centrada=True)
        px = origen + escala * x - lado * sin(angulo) / 2
        py = suelo - escala * altura - lado * cos(angulo) / 2
        if angulo:
            bloque = bloque.rotate(-angulo * 180 / pi, expand=True, resample=Image.Resampling.BICUBIC)
        d._image.paste(bloque, (round(px - bloque.width / 2), round(py - bloque.height / 2)), bloque)
    if impacto:
        x = origen + escala * (q2 - B/2)
        d.arc((x-43, y-43, x+43, y+43), 210, 330, fill=ORO, width=5)


def panel(d, superior, e, datos, eventos, t, multiple, congelado):
    """Dibuja un panel a la altura dada con datos y contactos hasta t segundos."""
    d.rounded_rectangle((76, superior, 1004, superior+455), 27, fill=PANEL)
    linea(d, 110, superior+28, "e = " + numero(e, 1), 49, ORO)
    n = bisect_right([c.tiempo for c in eventos], t)
    x1, v1, x2, v2, ec, total = datos[min(len(datos)-1, int(t / DT))]
    if congelado and not multiple:
        v1, v2 = eventos[0].despues
        ec = eventos[0].energia_despues
    impacto = bool(n and t - eventos[n-1].tiempo < 0.085)
    pista(d, superior+275, x1, x2, impacto)
    d.line((110, superior+315, 968, superior+315), fill="#514a43", width=2)
    linea(d, 110, superior+341, f"v₁  {numero(v1)} m/s", 33, matematica=True)
    linea(d, 540, superior+341, f"v₂  {numero(v2)} m/s", 33, matematica=True)
    energia = f"E total  {numero(total)} J" if multiple else f"E cinética  {numero(ec)} J"
    linea(d, 110, superior+395, energia, 32, GRIS)
    if multiple:
        linea(d, 540, superior+395, f"Choques  {n}", 32, ORO)


def escena(t, simulaciones):
    """Devuelve el fotograma de comparación para el tiempo de vídeo t en s."""
    contacto = simulaciones[0][1][0].tiempo
    multiple = t >= 15
    reloj = min(DURACION, contacto + 2*(t-15)) if multiple else min(contacto, t-3)
    congelado = reloj >= (DURACION if multiple else contacto)
    im, d = base("CUARTO DE TUBO  /  DOS MASAS IGUALES")
    linea(d, 82, 310, "Choques múltiples" if multiple else "El primer choque", 73)
    estado = ("Fin de la simulación" if multiple else "Pausa en el primer contacto") if congelado else ("Velocidad ×2" if multiple else "Velocidad 1×")
    linea(d, 84, 415, f"{estado}   ·   t = {numero(reloj)} s", 35, ORO, True)
    for y, e, (datos, eventos, _) in zip((531, 1021), RESTITUCIONES, simulaciones):
        panel(d, y, e, datos, eventos, reloj, multiple, congelado)
    linea(d, 82, 1550, f"m = {numero(M,1)} kg   ·   μ = {numero(MU)}   ·   k = {numero(K,0)} N/m", 35, GRIS, True)
    return im


def tarjetas(simulaciones):
    """Devuelve las cuatro imágenes fijas de portada, fórmulas, datos y cierre."""
    portada, d = base("FÍSICA  /  RESTITUCIÓN")
    d.rounded_rectangle((80, 365, 1000, 1250), 35, fill=VINO)
    linea(d, 135, 475, "Dos masas,", 130)
    linea(d, 135, 642, "un choque", 130)
    linea(d, 138, 850, "e = 0,2  vs  e = 0,9", 62, ORO)
    pista(d, 1470, -pi*R/2, 1.0)

    formulas, d = base("MODELO")
    linea(d, 82, 312, "Las fuerzas y el choque", 70)
    grupos = (
        ("Choque entre masas iguales",
         ["v₁⁺ = [(1 − e)v₁⁻ + (1 + e)v₂⁻] / 2",
          "v₂⁺ = [(1 + e)v₁⁻ + (1 − e)v₂⁻] / 2"],
         f"m = {numero(M,1)} kg por bloque   ·   e = 0,2 o 0,9"),
        ("Resorte en compresión", ["Fₖ = −k máx(0, x₂ + b/2 − x_C)"],
         f"k = {numero(K,0)} N/m   ·   b = {numero(B)} m   ·   x_C = {numero(XC)} m"),
        ("Fricción en el suelo", ["F = −μmg sgn(v)"],
         f"μ = {numero(MU)}   ·   g = 9,81 m/s²"),
    )
    for y, (titulo, expresiones, valores) in zip((490, 877, 1220), grupos):
        d.rounded_rectangle((76,y,1004,y+(340 if len(expresiones)==2 else 295)), 22, fill=PANEL)
        linea(d, 110, y+32, titulo, 44, ORO)
        for i, expresion in enumerate(expresiones):
            linea(d, 110, y+105+i*61, expresion, 42, matematica=True)
        linea(d, 110, y+110+len(expresiones)*61, valores, 34, GRIS, True)

    veredicto, d = base("RESULTADOS MEDIDOS")
    linea(d, 82, 310, "El reparto de velocidad", 72)
    linea(d, 82, 440, f"Rapidez al pie   {numero(simulaciones[0][2])} m/s", 50, ORO)
    for y, e, (datos, eventos, _) in zip((565,1060), RESTITUCIONES, simulaciones):
        d.rounded_rectangle((76,y,1004,y+420), 24, fill=PANEL)
        linea(d, 112, y+32, f"e = {numero(e,1)}", 55, ORO)
        v1, v2 = eventos[0].despues
        linea(d, 110, y+121, "Tras el primer choque", 33, GRIS)
        linea(d, 110, y+175, f"v₁  {numero(v1)} m/s     v₂  {numero(v2)} m/s", 46, matematica=True)
        linea(d, 110, y+265, f"{len(eventos)} choques en {DURACION} s    ·    {numero(datos[-1,5])} J al final", 37)
        linea(d, 110, y+327, f"Compresión máxima  {numero(compresion(max(datos[:,2])))} m", 37)

    cierre, d = base(" ")
    onda(d, 390, 665, 300, 61)
    linea(d, 540, 846, "Ciencia y tecnología", 72, centrada=True)
    linea(d, 540, 942, "sin humo", 72, centrada=True)
    linea(d, 540, 1100, "@reoxlab", 57, ORO, centrada=True)
    linea(d, 540, 1240, "Suscríbete", 38, GRIS, centrada=True)
    linea(d, 84, 1575, "Música  ·  Heroic Age  /  Kevin MacLeod  /  CC BY 4.0", 29, GRIS)
    return portada, formulas, veredicto, cierre


def exportar():
    """Simula ambos paneles y exporta los datos y el vídeo. Devuelve None."""
    simulaciones = [simular(e) for e in RESTITUCIONES]
    resumen = [
        dict(e=e, mu=MU, rapidez_pie_m_s=pie, choques=[asdict(c) for c in eventos],
             energia_final_J=float(datos[-1,5]),
             compresion_max_m=compresion(max(datos[:,2])))
        for e, (datos, eventos, pie) in zip(RESTITUCIONES, simulaciones)
    ]
    (RAIZ / "resultados.json").write_text(json.dumps(resumen, indent=2) + "\n")
    portada, formulas, veredicto, cierre = tarjetas(simulaciones)
    pausa = escena(10, simulaciones)
    fin = escena(25, simulaciones)
    salida = RAIZ / "choque-cuartotubo-v100-9x16.mp4"
    temporal = salida.with_suffix(".tmp.mp4")
    orden = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
             "-video_size", f"{ANCHO}x{ALTO}", "-framerate", str(FPS), "-i", "pipe:0",
             "-i", str(RAIZ / "assets/heroic-age.mp3"), "-map", "0:v", "-map", "1:a",
             "-c:v", "libx264", "-preset", "veryfast", "-threads", "4", "-crf", "18",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
             "-af", "volume=0.65,afade=t=out:st=42:d=3", "-t", "45",
             "-movflags", "+faststart", str(temporal)]
    fijos = {id(im): im.tobytes() for im in (portada, formulas, veredicto, cierre, pausa, fin)}
    with subprocess.Popen(orden, stdin=subprocess.PIPE) as proceso:
        with proceso.stdin as flujo:
            for i in range(45 * FPS):
                t = i / FPS
                if t < 3:
                    im = portada
                elif t < 15:
                    im = escena(t, simulaciones) if t < 3.7 else pausa
                elif t < 27:
                    im = escena(t, simulaciones) if t < 22.2 else fin
                elif t < 35:
                    im = formulas
                elif t < 42:
                    im = veredicto
                else:
                    im = cierre
                fijo = fijos.get(id(im))
                flujo.write(fijo if fijo is not None else im.tobytes())
        if proceso.wait():
            raise RuntimeError("Falló la codificación de FFmpeg.")
    temporal.replace(salida)


if __name__ == "__main__":
    exportar()
