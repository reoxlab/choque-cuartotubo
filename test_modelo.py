"""Controles analíticos de ambos paneles."""
from math import sqrt

import numpy as np
import pytest

from modelo import B, G, M, MU, R, RESTITUCIONES, XB, XW, avanzar, simular


@pytest.fixture(scope="module", params=RESTITUCIONES)
def panel(request):
    """Devuelve el coeficiente solicitado por pytest y su trayectoria."""
    return request.param, simular(request.param)


def test_velocidad_pie_tubo(panel):
    """Compara la rapidez al pie del panel con la referencia en m/s."""
    _, (_, _, pie) = panel
    assert pie == pytest.approx(sqrt(2 * G * R), rel=0.01)


def test_momento_choque(panel):
    """Verifica la conservación del momento en cada choque del panel."""
    _, (_, eventos, _) = panel
    for evento in eventos:
        assert M * sum(evento.despues) == pytest.approx(M * sum(evento.antes), abs=1e-13)


def test_perdida_energia_choque(panel):
    """Verifica la pérdida cinética en J a partir de la velocidad relativa."""
    e, (_, eventos, _) = panel
    for evento in eventos:
        relativa = M * (evento.antes[0] - evento.antes[1])**2 / 4
        assert evento.energia_antes - evento.energia_despues == pytest.approx(
            (1 - e**2) * relativa, rel=0.02
        )


def test_resorte_sin_pared(panel):
    """Comprueba que la cara derecha del bloque 2 permanece antes de la pared."""
    _, (datos, _, _) = panel
    assert np.max(datos[:, 2]) + B / 2 < XW


def test_trabajo_friccion():
    """Compara la pérdida cinética con el trabajo, incluso al detenerse."""
    inicial = 0.4
    for dt in (0.1, 1.0):
        x, v = avanzar(0.0, inicial, dt, True)
        assert M * (inicial**2 - v**2) / 2 == pytest.approx(MU * M * G * x, rel=0.02)
        assert 0 <= x < XB - B
        assert v >= 0


def test_choques_multiples(panel):
    """Cuenta los choques y verifica que la energía no sube entre muestras."""
    _, (datos, eventos, _) = panel
    assert len(eventos) >= 3
    assert np.min(datos[:, 2] - datos[:, 0]) >= B - 1e-12
    assert np.all(np.diff(datos[:, 5]) <= 1e-12)
