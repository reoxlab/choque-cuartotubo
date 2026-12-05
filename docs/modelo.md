# Modelo y verificación

Se toma como origen el pie del cuarto de tubo. En el arco se usa la
distancia firmada x = s − πR/2, donde s se mide desde el extremo alto y
R = 0,50 m es el radio y la altura h. La altura es R[1 − cos(x/R)].
La aceleración tangencial es g sen(−x/R) = g cos(s/R), donde g = 9,81 m/s².
La forma g sen θ corresponde al ángulo θ medido desde el pie.

Cada bloque tiene masa m = 1,00 kg y lado b = 0,20 m. El bloque 2 parte
con centro en xB = 1,00 m y cara derecha en 1,10 m. El resorte tiene
constante k = 20 N/m, longitud natural l₀ = 0,80 m y anclaje en
xW = 2,60 m. La compresión comienza en xC = xW − l₀ = 1,80 m.
La fuerza es −k máx(0, x₂ + b/2 − xC), donde x₂ es el centro del bloque 2.

En el suelo, la fricción se opone al movimiento con magnitud μmg, donde
μ es el coeficiente de Coulomb. Se corta el avance al detenerse. En reposo
el resorte puede mover al bloque 2 si su fuerza supera μmg. Se usa μ como
umbral estático y como coeficiente cinético. El impacto se resuelve al
cerrarse la separación x₂ − x₁ − b, donde x₁ es la posición del bloque 1.
Se conserva el momento y se invierte la velocidad relativa multiplicada
por e, donde e = 0,2 o 0,9. Se representa cada bloque con un cuadrado en
una dinámica unidimensional.

## Controles a mano

Por conservación de energía se obtiene √(2gh) = 3,13209 m/s, donde h es
la altura inicial. Entre el pie y el primer choque se recorren 0,80 m.
Por trabajo y energía se obtiene √[2gh − 2μg(xB − b)] = 2,92479 m/s al
contacto para μ = 0,08. Las fracciones de esa velocidad que reciben ambos
bloques son 0,40 y 0,60 para e = 0,2, mientras que para e = 0,9 son 0,05
y 0,95. Las estimaciones de §3 del SPEC usan la rapidez al pie como
rapidez incidente.

El bloque 2 recorre 0,70 m desde el choque hasta tocar el resorte. Se
iguala su energía cinética al salir del choque con kδ²/2 + μmg(0,70 + δ),
donde δ es la compresión máxima en metros. Se obtiene 0,278 m para
e = 0,2 y 0,537 m para e = 0,9 con μ = 0,08. La cara derecha alcanza
2,078 m y 2,337 m, respectivamente. El factor 1 − e² da pérdidas de 96 %
y 19 % de la energía cinética relativa de cada choque.

## Resultados

| μ | e | Rapidez al pie (m/s) | Velocidades tras el primer choque (m/s) | Choques en 15 s | Energía final (J) | Compresión máxima (m) |
|---:|---:|---:|---:|---:|---:|---:|
| 0,10 | 0,2 | 3,13209 | 1,148 / 1,722 | 2 | 0,000 | 0,237 |
| 0,10 | 0,9 | 3,13209 | 0,144 / 2,727 | 2 | 0,000 | 0,504 |
| 0,08 | 0,2 | 3,13209 | 1,170 / 1,755 | 3 | 0,000 | 0,278 |
| 0,08 | 0,9 | 3,13209 | 0,146 / 2,779 | 3 | 0,000 | 0,537 |

La tabla compara los parámetros del SPEC con los del vídeo. Se toma
μ = 0,08 para obtener el tercer choque en ambos paneles con el mismo
resorte y la misma geometría. El bloque 1 vuelve al arco después del
segundo choque con e = 0,9. Con e = 0,2 permanece en el suelo. La
configuración original se reproduce con simular(e, mu=MU_SPEC).

Se simula con Python durante 15 s. El paso de 0,0001 s es pequeño frente
a √(m/k) = 0,224 s. Se obtiene la aceleración conservativa de la diferencia
de potencial entre extremos y se itera tres veces con la velocidad media.
Se resuelve el impacto por bisección dentro del paso y se completa el
resto con las velocidades posteriores. El cruce del pie se aproxima a
la escala del paso. Se guardan los contactos y energías en resultados.json.

Se reproduce a 1× hasta el primer choque y se congela el resultado para
leer las velocidades. A los 15 s se reanuda a 2× y, al alcanzar los 15 s
simulados, se mantiene el último estado hasta el bloque de fórmulas.

## Música

Se reutiliza el MP3 de /home/rixuko/flor-animada/assets/heroic-age.mp3.
Se recorta a 45 s, se ajusta el volumen y se aplica un fundido de salida.
“Heroic Age”, de Kevin MacLeod, Incompetech, ISRC USUAN1100848.
[Ficha de la pista](https://www.incompetech.com/music/royalty-free/index.html?isrc=USUAN1100848) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Grafo local

Se extrae el grafo del código con Graphify en Magi y se deja sin
etiquetas semánticas. Se ejecutan graphify update . y
graphify cluster-only . --no-label. El directorio graphify-out/ se
excluye del control de versiones.
