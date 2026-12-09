# SPEC — choque-cuartotubo v1.1.0 (RE-RENDER, esqueleto maestro)

## Contexto

Re-render de `choque-cuartotubo` v1.0.0 a v1.1.0. La v1.0.0 NO cumple
el esqueleto maestro (guía de marca §2.3). Triaje verificado en la VM
el 2026-12-09 sobre `~/workspace/reoxlab/choque-cuartotubo-v100-9x16.mp4`
(ffprobe: 1080×1920, 30 fps, **45,000000 s**, h264 + AAC; md5
`baf3f40750f99a096d44e22d456e3b6b`; audio media −20,1 dB, máx −3,8 dB,
sin recorte):

- t=0: **portada estática** («Dos masas, un choque», e = 0,2 vs e = 0,9)
  con la simulación reducida a una franja fina abajo (~1/3 inferior del
  cuadro o menos); cabecera solo con la onda v6 + texto «REOX LAB»
  (sin el gráfico del logo v2); «Simulado con Python» en el pie
  (y≈1730), no en pastilla bajo la cabecera.
- t=22: los dos paneles (e = 0,2 y e = 0,9) con v₁, v₂ y energía en
  vivo; **sin fragmento de código** a mitad del vídeo.
- t=39: veredicto «El reparto de velocidad» con los números correctos
  (3,13 m/s al pie; e = 0,2 → 1,17/1,75 m/s, comp. 0,28 m;
  e = 0,9 → 0,15/2,78 m/s, comp. 0,54 m; 3 choques en 15 s por panel).
- t=43,5: tarjeta final sobre fondo **carbón (no vino)**, onda v6
  grande, lema y @reoxlab, «Suscríbete» sin ¡! y en blanco, y la
  línea de crédito de la música («Música · Heroic Age / Kevin
  MacLeod / CC BY 4.0») DENTRO del vídeo.

La simulación y los números medidos NO cambian. El texto de
publicación se conserva tal cual
(`~/workspace/reoxlab/choque-cuartotubo-texto-publicacion.md`;
el del repo lleva además una leyenda de crédito — ver «Qué quitar»).
**Agendado sáb 9 ene 2027 19:00 CST en las 5 redes** (tabla maestra
fila 64; registro fila 9ene). FB y YouTube ya están programados EN
PLATAFORMA con la v1.0.0 (cron `schedule-choque-cuartotubo-fb-yt-dec12`,
que corrió sáb 12 dic 19:00) y CONSERVAN la v1.0.0; solo se actualiza
el cron de IG/Threads (`publish-choque-cuartotubo-ig-threads`,
9 ene 2027 19:00).

Repo: `/home/rixuko/choque-cuartotubo` (rama `dev`, remoto `origin`
Gitea `fpena/choque-cuartotubo`; clon en SAL-9000, HEAD
`e1d4cd11d22cff4a4c505aec5b722dd7c5bc8e26` = origin/dev, árbol limpio,
verificado 2026-12-09). Simulación: Python + numpy (modelo.py;
`MU = 0.08`, `MU_SPEC = 0.10` — ver corrección fáctica nº 1).
Render: `render.py` (PIL + ffmpeg). Música v1.0.0: `assets/heroic-age.mp3`
(«Heroic Age», Kevin MacLeod, CC BY 4.0). Logo v2:
`/home/rixuko/logo-v2.png`.

## PROHIBIDO re-correr la simulación

Los 15 s de física por panel YA están simulados y medidos
(`resultados.json`, `docs/modelo.md`). **NO se vuelve a correr
`simular()` ni se cambian parámetros, masas, geometría ni
restituciones.** El re-render es SOLO un re-corte del vídeo a partir
de los mismos datos y los mismos números medidos. Si el render
necesita regenerar los fotogramas, lo hace desde `resultados.json`
y los parámetros ya verificados, sin cambiarlos.

## Entrega

- Vídeo: `choque-cuartotubo-v110-9x16.mp4`, **45,0 s exactos**,
  1080×1920, 30 fps, h264, **con pista de audio real** (música CC0,
  sin voz genérica, sin narración). (`*.mp4` está en `.gitignore`:
  el vídeo NO se commitea; el commit lleva solo código, tests y docs.)
- Español en pantalla, **Montserrat** (DejaVu Sans solo para los
  glifos que Montserrat no trae: μ, subíndices, ẋ), unidades SI
  (m, m/s, J, N/m, s), **una cifra por plano**, coma decimal.
- Sin leyenda de crédito al autor original en el vídeo ni en el
  texto (ver «Qué quitar»).
- Toda función nueva o tocada lleva comentario/docstring en español.
- Tests en verde (pytest del proyecto, desde la raíz).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD, tests,
  md5 del vídeo y números medidos.

## Esqueleto maestro (45 s, guía §2.3)

Capas fijas: logo v2 (gráfico, no solo texto) en cabecera desde el
fotograma 0 junto a `REOX LAB`; pastilla «Simulado con Python» bajo
la cabecera (y ≈ 130–200), nunca en la franja inferior; simulación
a cuadro completo 9:16 (los dos paneles e = 0,2 / e = 0,9 llenan el
cuadro, sin franja estática ni aire negro); música CC0; zonas
seguras libres.

1. **0–3 s — Gancho:** los dos bloques YA en movimiento desde el
   fotograma 0 (el bloque 1 bajando por el cuarto de tubo y el
   bloque 2 en reposo al pie, en ambos paneles), con la pregunta
   en grande encima (1 línea): «¿Rebota o se queda?». Cero código.
   Nada de portada estática.
2. **3–10 s — Referencia:** dos masas iguales m = 1,0 kg; cuarto de
   tubo R = h = 0,50 m; el bloque 2 en reposo en x = 1,00 m, unido
   por un resorte k = 20 N/m a la pared en x = 2,60 m; suelo con
   fricción μ = 0,08.
3. **10–20 s — Cambio:** el descenso a velocidad real (1×) hasta el
   primer choque (t ≈ 0,68 s de física), con v₁, v₂ y energía
   cinética en vivo en cada panel; se señala la rapidez al pie:
   **3,13 m/s**.
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave del código real (`modelo.py`,
   función `choque`), letra grande:
   `centro = (v1 + v2) / 2`,
   `rebote = e * (v1 - v2) / 2`,
   `return centro - rebote, centro + rebote`.
   El archivo completo queda en el repo y enlazado en la descripción.
5. **24–36 s — Contraste:** choques múltiples a ×2 con contador de
   choques y energía total en vivo; se ve la diferencia entre
   paneles: con e = 0,2 ambas masas avanzan juntas a la derecha;
   con e = 0,9 el bloque 1 casi se detiene, el bloque 2 rebota
   fuerte y, tras el segundo choque, el bloque 1 vuelve a subir
   por el tubo.
6. **36–42 s — Veredicto:** se responde la pregunta inicial con el
   número MEDIDO: al pie del tubo **3,13 m/s**; tras el primer
   choque, con e = 0,2 los bloques salen a **1,17 y 1,75 m/s** y el
   resorte se comprime **0,28 m**; con e = 0,9 salen a **0,15 y
   2,78 m/s** y la compresión llega a **0,54 m**; **3 choques en
   15 s** en cada panel.
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E`, «¡Suscríbete!» en dorado, lema «Ciencia y tecnología
   sin humo» en blanco, `@reoxlab` en dorado. Solo al final.

## Números (NO cambian; medidos en la v1.0.0, μ = 0,08)

| Magnitud | e = 0,2 | e = 0,9 |
|---|---:|---:|
| Rapidez al pie del tubo (m/s) | **3,13** | **3,13** |
| Rapidez al contacto, tras la fricción (m/s) | 2,92 | 2,92 |
| v₁ tras el primer choque (m/s) | **1,17** | **0,15** |
| v₂ tras el primer choque (m/s) | **1,75** | **2,78** |
| Instante del primer choque (s) | 0,68 | 0,68 |
| Choques en 15 s | **3** | **3** |
| Energía final (J) | 0,00 | 0,00 |
| Compresión máxima del resorte (m) | **0,28** | **0,54** |

Parámetros fijos: m = 1,0 kg por bloque; g = 9,81 m/s²; h = R = 0,50 m;
b = 0,20 m; x_B = 1,00 m; x_W = 2,60 m; l₀ = 0,80 m (x_C = 1,80 m);
k = 20 N/m; μ = 0,08; e = 0,2 y 0,9. Pérdida de energía cinética
relativa por choque: (1 − e²): 96 % con e = 0,2; 19 % con e = 0,9.
Con e = 0,9 el bloque 1 vuelve al arco después del segundo choque
(velocidad −1,87 m/s); con e = 0,2 permanece en el suelo.

## Qué quitar respecto a v1.0.0

- La portada estática de 0–3 s (ahora gancho con la simulación en
  movimiento + pregunta «¿Rebota o se queda?» desde t=0).
- La simulación en franja estrecha (ahora los dos paneles llenan
  el cuadro 9:16).
- La onda v6 como único símbolo en la cabecera (ahora el gráfico
  del logo v2 junto a «REOX LAB» desde t=0).
- «Simulado con Python» en el pie y≈1730 (ahora pastilla bajo la
  cabecera, y ≈ 130–200).
- La tarjeta final sobre fondo carbón (ahora el diseño vino único);
  «Suscríbete» sin ¡! y en blanco (ahora «¡Suscríbete!» dorado y
  @reoxlab dorado).
- La línea de crédito de la música DENTRO del vídeo (la atribución
  queda solo en el texto de publicación).
- La música «Heroic Age» (CC BY 4.0): sustituir por música propia
  CC0 1.0 sintetizada de Reox Lab, 45 s, nivel medio ≈ −20 dB
  (la v1.0.0 medía −20,1 dB de media, −3,8 dB de máx, sin recorte:
  ese es el objetivo), con fundido de salida. La pista Heroic Age
  queda fuera del render v1.1.0.
- La leyenda de crédito al reel original: el `texto-publicacion.md`
  DEL REPO lleva «Inspirado en el reel de @textbook_in_motion» +
  enlace al reel — prohibida desde 2026-12-07 14:48; quitarla del
  texto que usa el cron. (El texto de la VM
  `~/workspace/reoxlab/choque-cuartotubo-texto-publicacion.md` ya
  NO la lleva: correcto, no reintroducirla.)

## Correcciones fácticas

1. **μ = 0,08, no 0,10.** La SPEC v1.0.0 §2 fijaba μ = 0,10, pero
   el vídeo se renderizó con μ = 0,08 (`modelo.py`: `MU = 0.08`,
   `MU_SPEC = 0.10`; `docs/modelo.md` lo documenta: con 0,10 hay
   2 choques por panel, con 0,08 hay 3). Todos los números medidos
   de esta SPEC corresponden a μ = 0,08. La v1.1.0 adopta μ = 0,08
   como valor del vídeo; el 0,10 de la SPEC v1.0.0 queda derogado
   para el vídeo (se conserva en `docs/modelo.md` solo como
   comparación).
2. **#cfd es un error: quitarlo.** Es mecánica (choques,
   restitución, resorte, fricción), no fluidos. Al actualizar el
   cron de IG/Threads hay que QUITAR `#cfd` del pie: aparece en
   el caption (`#ReoxLab #fisica #mecanica #coeficientederestitucion
   #simulacion #cfd`), en el texto corto de Threads
   (`#ReoxLab #cfd`) y en el texto de TikTok
   (`#ReoxLab #fisica #mecanica #cfd`). Los demás hashtags se
   conservan. (Decisión ya tomada; no reabrir.)

## Render

Reutilizar `render.py` adaptando duraciones y escenas al esqueleto
de arriba (la simulación no cambia): salida
`choque-cuartotubo-v110-9x16.mp4` (hoy la línea 204 fija
`choque-cuartotubo-v100-9x16.mp4`; cambiar el nombre), 45,0 s,
1080×1920, 30 fps, h264 + AAC. La función `base()` dibuja hoy la
onda v6 y el «Simulado con Python» del pie: sustituir por logo v2
(`/home/rixuko/logo-v2.png`) en cabecera y pastilla bajo ella; la
función `onda()` (símbolo v6) deja de usarse en la cabecera y en la
tarjeta final. Entorno SAL-9000: venv de render
`/home/rixuko/venvs/reoxlab-render` (numpy, Pillow, pytest);
Montserrat en `~/.fonts/Montserrat-Variable.ttf` (variable
`MONTSERRAT` si cambia la ruta); ffmpeg con libx264 y AAC.
Añadir/actualizar tests: duración 45,0 s; 1080×1920; 30 fps; pista
de audio presente; primer fotograma con simulación en movimiento
(no portada); fragmento de código presente a 20–24 s; tarjeta
final vino solo en los últimos 3 s; logo v2 presente en cabecera.

## Verificación antes de entregar

- `ffprobe`: 1080×1920, 30 fps, 45,0 s, pista de audio presente
  (AAC; media ≈ −20 dB, sin recorte).
- Fotogramas leídos: t≈0 (gancho en movimiento + pregunta), t≈22
  (núcleo técnico), t≈39 (veredicto), t≈43,5 (tarjeta vino).
- `md5sum` del vídeo anotado en el informe.
- `pytest -q` en verde (6 tests de `test_modelo.py` + los nuevos
  de render).
- `git status` limpio tras el push; HEAD = origin/dev
  (verificar con `git ls-remote origin dev`; NUNCA `git log`).
- Crons (SOLO tras verificar): actualizar SOLO el cron de
  IG/Threads (`publish-choque-cuartotubo-ig-threads`, 9 ene 2027
  19:00) a la v1.1.0, QUITANDO `#cfd` del pie (caption, texto
  corto de Threads y TikTok) y confirmando que el texto NO lleva
  la leyenda «Inspirado en el reel de @textbook_in_motion».
  FB/YT ya programados en plataforma conservan la v1.0.0 (no se
  tocan). X no se toca en esta SPEC.

## Antes de lanzar

Copiar esta SPEC a `/home/rixuko/choque-cuartotubo/SPEC.md` en
SAL-9000 (sustituye a la SPEC v1.0.0; la anterior queda en el
historial de git). Lanzar solo tras el sí expreso NUEVO de
Francisco tras el aviso de control de riesgo al clonar
(2026-12-09 ~00:12); el clon está intacto, HEAD e1d4cd1.
