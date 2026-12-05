# SPEC — choque-cuartotubo v1.0.0

Versión Reox Lab del reel de @textbook_in_motion «Two Masses Collide After a
Quarter Pipe: e = 0.2 vs e = 0.9» (DfH_IfBsUaA, 30 oct 2026, verificado por
navegador 2026-12-05 17:24 CST). Autorización expresa de Francisco 2026-12-05
17:33 CST («Sí, sigan con el choque-cuartotubo en Magi a pesar del aviso»),
después del aviso de control de riesgo de las 17:30 CST. Alcance: repo
fpena/choque-cuartotubo, rama dev, Magi, usuario rixuko. Codex Plus autorizado.

## 1. Física (la del original, verificada en pantalla)

Dos masas iguales m. La masa ① baja deslizándose por un cuarto de tubo sin
fricción (altura h, radio R, μ = 0 en la curva) y llega al pie del tubo
(x = 0) con v = √(2gh). La masa ② está en reposo en el punto B, unida por un
resorte k a una pared vertical a la derecha. Suelo horizontal con fricción de
Coulomb μ. Choque entre las dos masas con coeficiente de restitución e.
Fórmulas en pantalla en el original (para masas iguales, ⁻ antes del choque,
⁺ después):

- En el tubo (x₁ < 0): m·ẍ₁ = mg·sin(−x₁/R)
- En el suelo (x > 0): m·ẍ = −μmg·sgn(ẋ) + Fₖ
- Resorte: Fₖ = −k·(x₂ + b/2 − x_C)⁺ (solo su parte positiva: actúa solo
  cuando la cara derecha de la masa ② pasa x_C)
- Choque (x₂ − x₁ = b): ẋ₁⁺ = ½[(1−e)ẋ₁⁻ + (1+e)ẋ₂⁻],
  ẋ₂⁺ = ½[(1+e)ẋ₁⁻ + (1−e)ẋ₂⁻]

El ciclo se repite: tras el choque la masa ② comprime el resorte, rebota,
hay segundo choque, la masa ① vuelve a subir por el tubo y el ciclo continúa.

## 2. Valores reales (el original NO da ninguno: m, h, k, R, μ, b son solo símbolos)

Elegidos para que el contraste e = 0,2 vs e = 0,9 sea bien visible y que
quepan varios choques en el vídeo. Documentarlos también en README.md y en
docs/modelo.md con esta justificación.

| Símbolo | Valor | Justificación |
|---|---|---|
| m | 1,0 kg (cada masa) | Masas iguales, como en el original |
| g | 9,81 m/s² | |
| h = R | 0,50 m | Tubo de medio metro; v al pie = √(2·9,81·0,50) = **3,13 m/s** |
| b | 0,20 m | Lado del bloque (cuadrado gris, como el original) |
| x_B | 1,00 m | Centro de la masa ② en reposo; cara derecha en 1,10 m |
| x_W | 2,60 m | Pared vertical a la derecha |
| l₀ | 0,80 m | Longitud natural del resorte → x_C = x_W − l₀ = **1,80 m** |
| k | 20 N/m | Ver §3: compresión máxima ≈ 0,55 m con e = 0,9 |
| μ | 0,10 | a_fricción = μg = 0,981 m/s² |
| e | 0,2 y 0,9 | Los dos paneles del original |

## 3. Números de control (verificar a mano antes de renderizar)

- v al pie del tubo: 3,13 m/s (√(2gh)); el integrador debe darlo dentro del 1 %.
- Primer choque, e = 0,9: ẋ₁⁺ = 0,05·3,13 = 0,16 m/s; ẋ₂⁺ = 0,95·3,13 = 2,98 m/s.
  La masa ① casi se detiene; la ② toma casi toda la velocidad.
- Primer choque, e = 0,2: ẋ₁⁺ = 0,40·3,13 = 1,25 m/s; ẋ₂⁺ = 0,60·3,13 = 1,88 m/s.
  Ambas avanzan juntas a la derecha.
- Compresión máxima del resorte (estimada con fricción): e = 0,9 ≈ 0,55 m
  (cara derecha máx ≈ 2,35 m < 2,60 m, SIN tocar la pared); e = 0,2 ≈ 0,40 m.
  Si el cálculo da penetración de la pared, ajustar x_W y documentarlo.
- Pérdida de energía por choque: factor (1 − e²) de la energía cinética
  relativa (e = 0,2 → 96 %; e = 0,9 → 19 %).

## 4. Modelo numérico

- Integrar la masa ① sobre el arco (s ∈ [0, πR/2], θ = s/R, a_t = g·sin θ)
  hasta el pie; después, ambas masas en el suelo con fricción de Coulomb
  (a = −μg·sgn(ẋ); si |ẋ| < μg·dt, la masa se detiene: no invertir el signo),
  resorte solo en su parte positiva, y choque instantáneo con las fórmulas
  de §1 cuando x₂ − x₁ = b (detectar el contacto con paso fino, dt ≤ 1e-4 s
  o detección de eventos; justificar la elección en docs/modelo.md).
- Simular 15 s de física por panel. Registrar cada choque (instante,
  velocidades antes/después, energía antes/después) para el veredicto.
- Python + Numba si hace falta; la integración es ligera, Python puro con
  numpy basta si el rendimiento lo permite. Citar la herramienta en pantalla
  y en README/docs («Simulado con Python + Numba» o «Simulado con Python»,
  según lo usado).

## 5. Tests (pytest, todos deben pasar)

1. `test_velocidad_pie_tubo`: v al pie = √(2gh) dentro del 1 %.
2. `test_momento_choque`: el momento total se conserva en el instante del
   choque (a precisión numérica) para e = 0,2 y e = 0,9.
3. `test_perdida_energia_choque`: la pérdida de energía cinética por choque
   es (1 − e²) de la energía cinética relativa, dentro del 2 %.
4. `test_resorte_sin_pared`: la cara derecha de la masa ② nunca pasa x_W
   (sin penetración de la pared) en los 15 s, para ambos e.
5. `test_trabajo_friccion`: en un tramo de suelo sin resorte ni choque, el
   trabajo de la fricción iguala la pérdida de energía cinética (dentro del
   2 %).
6. `test_choques_multiples`: hay al menos 3 choques en 15 s para ambos e, y
   la energía total decrece monótonamente entre choques.

## 6. Vídeo (9:16, 1080×1920, 30 fps, ~45 s, h264 + AAC)

Estructura (la del original es un bucle lento sin números; la versión Reox
Lab es prolija: valores reales, velocidades y energías visibles, ritmo
legible):

- 0–3 s: portada «Dos masas, un choque» + e = 0,2 vs e = 0,9.
- 3–15 s: descenso + primer choque, ambos paneles a velocidad real (1×),
  con v₁, v₂ y energía cinética en vivo en cada panel.
- 15–27 s: fase de choques múltiples a ×2, con contador de choques y
  energía total en vivo (el contraste entre paneles debe verse: con e = 0,9
  la masa ① se queda casi quieta y la ② rebota fuerte; con e = 0,2 ambas
  avanzan juntas).
- 27–35 s: las fórmulas del choque (masas iguales), del resorte y de la
  fricción, en español y con los valores reales.
- 35–42 s: veredicto con los números medidos (v al pie 3,13 m/s; reparto de
  velocidades del primer choque por e; nº de choques en 15 s; energía
  restante al final por panel; compresión máxima del resorte).
- 42–45 s: tarjeta de suscripción (lema «Ciencia y tecnología sin humo» +
  @reoxlab), SOLO al final, nunca en medio.

Marca Reox Lab: Vino #80001E, Dorado #CCA757, Carbón #131315; Montserrat
(para glifos que Montserrat no trae — μ, subíndices, ẋ — usar DejaVu Sans);
símbolo v6 (onda). Todo en español y sistema métrico. Sin voz genérica.
Música de fondo libre de derechos y documentada: «Heroic Age» de Kevin
MacLeod (Incompetech, CC BY) — buscar el archivo en Magi en los proyectos
anteriores (p. ej. /home/rixuko/flor-animada/ o similar); si no aparece,
descargarlo de incompetech.com y dejar constancia de la licencia en
docs/modelo.md. OJO: la atribución en el borrador de publicación debe decir
CC BY 4.0 (la ficha actual de Incompetech), no 3.0.

## 7. Entregables (en este orden)

1. Este SPEC (ya escrito) + README.md + docs/modelo.md (modelo, valores,
   justificaciones, desviaciones y caveats con honestidad).
2. Código + tests (pytest, todos en verde) + `requisitos.txt` o entorno
   documentado.
3. Vídeo renderizado EN MAGI (`choque-cuartotubo-v100-9x16.mp4`, 1080×1920,
   30 fps, ~45 s) + fotogramas de verificación leídos por el coordinador.
4. Texto de publicación en español (título + pie + hashtags) en
   `texto-publicacion.md`.
5. Nota en el baúl de Obsidian en Magi (`/home/reox/reoxlab/ReoxLab/Notas/
   Proyectos/choque-cuartotubo/Veredicto.md`): propietario reox:reox, modo
   664, ACL user:rixuko:rw- (hacer chown/chmod/setfacl TODO bajo `sudo -n`,
   en ese orden, o falla por permisos).
6. Graphify local en Magi (`graphify-out/` en .gitignore; la llave de
   Gemini puede estar vacía: dejar sin etiquetar y documentarlo).
7. Commit + push a `origin/dev` (el coordinador lo verifica; NO pushear
   antes de que él lo pida).
8. Copia del vídeo a `~/workspace/reoxlab/` con md5 (la hace el coordinador).

## 8. Reglas duras

- TODA función comentada en español (docstring: qué hace, parámetros, qué
  devuelve, lo no obvio), sin excepciones, incluyendo helpers y tests.
- Trabajo como rixuko en Magi. Modelos: NO Argon; solo Neon, Carbon y
  Hydrogen; Opus 5.5 reservado, no usarlo.
- Todo en español y sistema métrico. Citar la herramienta de simulación en
  pantalla y en docs. Tarjeta de suscripción solo al final. Sin voz genérica.
- No inventar números: todo número en pantalla o en el veredicto sale de la
  simulación o de los tests, y se documenta su origen.
