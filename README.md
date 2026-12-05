# Dos masas, un choque

Se simulan 15 s con Python para dos bloques que chocan en un suelo con
fricción. El primero baja por un cuarto de tubo liso y el segundo puede
comprimir un resorte. Se comparan dos coeficientes de restitución.

| Parámetro | Valor | Elección |
|---|---:|---|
| Masa de cada bloque | 1,00 kg | Se aplica el choque entre masas iguales. |
| Gravedad | 9,81 m/s² | Gravedad adoptada para el cálculo. |
| Altura y radio | 0,50 m | Cuarto de círculo con rapidez teórica al pie de 3,13 m/s. |
| Lado del bloque | 0,20 m | Fija la separación de centros al contacto. |
| Centro inicial del bloque 2 | 1,00 m | Su cara derecha inicia en 1,10 m. |
| Pared | 2,60 m | Anclaje fuera del recorrido de los bloques. |
| Longitud natural | 0,80 m | La compresión inicia en 1,80 m. |
| Constante del resorte | 20 N/m | Con e = 0,9, la compresión máxima del vídeo es 0,54 m. |
| Fricción del suelo | 0,08 en el vídeo y 0,10 en el SPEC | Se obtienen tres choques por panel con 0,08 y dos con 0,10. |
| Restitución | 0,2 y 0,9 | Se comparan el reparto de rapidez y la pérdida relativa. |

Se requiere Python 3, FFmpeg con libx264 y AAC, Montserrat variable y
DejaVu Sans. En Magi se busca Montserrat en ~/.fonts/Montserrat-Variable.ttf.
La variable MONTSERRAT permite indicar otra ruta.

    python3 -m pip install -r requisitos.txt
    python3 -m pytest -q
    python3 render.py

Se generan choque-cuartotubo-v100-9x16.mp4 y resultados.json. El JSON
contiene el registro de cada choque. [Modelo y controles](docs/modelo.md).
