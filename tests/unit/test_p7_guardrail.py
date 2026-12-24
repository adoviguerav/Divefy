"""Unit — p7_guardrail: extracción ES+EN, rangos, normalización y verificación por chunks.

El 5+5 del contrato vive en tests/acceptance/test_p7_generacion.py (congelado);
aquí van las invariantes de seguridad: variantes ES/EN, rangos numéricos,
separadores de miles, espacios alrededor de '/', rechazo de unidades compuestas
desconocidas y verificación estricta contra los chunks recuperados del turno.
"""

import pytest

from divefy.pipeline.p7_guardrail import extract_pairs, unverified_pairs, verify

CONSTANTES = [
    {"numero": "18", "unidad": "m/min"},
    {"numero": "10,3", "unidad": "m"},
    {"numero": "3", "unidad": "min"},
    {"numero": "12", "unidad": "h"},
    {"numero": "49", "unidad": "ºC"},
]


def test_compound_unit_wins_over_prefix():
    assert extract_pairs("sube a 18 m/min") == [("18", "m/min")]
    assert extract_pairs("sube a 30 m / min") == [("30", "m/min")]
    assert extract_pairs("ascend at 60 feet per minute") == [("60", "ft/min")]


def test_unknown_compound_denominator_does_not_match_bare_unit():
    # "30 m / hora" no es una unidad reconocida y jamás debe truncarse a ("30", "m").
    assert extract_pairs("sube a 30 m / hora") == []


def test_spelling_variants_es_and_en_normalize_to_canonical():
    assert extract_pairs("18 metros por minuto y 18 metros/min y 18 m/minuto") == [
        ("18", "m/min"),
        ("18", "m/min"),
        ("18", "m/min"),
    ]
    assert extract_pairs("Ascend at 18 meters per minute, stop at 5 meters for 3 minutes, wait 12 hours.") == [
        ("18", "m/min"),
        ("5", "m"),
        ("3", "min"),
        ("12", "h"),
    ]
    assert extract_pairs("agua a 49 °C, botella a 200 bares o 3000 psi, 33 pies, 10 segundos, 1.4 ATA") == [
        ("49", "ºC"),
        ("200", "bar"),
        ("3000", "psi"),
        ("33", "ft"),
        ("10", "s"),
        ("1,4", "atm"),
    ]


def test_ranges_extract_both_bounds():
    assert extract_pairs("Haz la parada de seguridad a 99-5 m durante 99-3 min.") == [
        ("99", "m"),
        ("5", "m"),
        ("99", "min"),
        ("3", "min"),
    ]
    assert extract_pairs("Espera entre 2 y 12 horas antes de volar.") == [
        ("2", "h"),
        ("12", "h"),
    ]
    assert extract_pairs("Wait from 3 to 5 minutes at 5 ± 1 meters.") == [
        ("3", "min"),
        ("5", "min"),
        ("5", "m"),
        ("1", "m"),
    ]


def test_decimal_point_trailing_zero_and_thousands_normalize():
    assert verify("en agua dulce son 10.3 m", CONSTANTES) == "ok"
    assert verify("sube a 18.0 m/min", CONSTANTES) == "ok"
    chunks = [{"texto": "Buceo en altitud hasta 2.400 m y botella a 3,000 psi."}]
    assert verify("En altitud hasta 2400 m con 3000 psi.", chunks=chunks) == "ok"


def test_non_diving_units_are_not_watched():
    assert extract_pairs("camina 10 km con 5 kg y paga 200 €") == []


@pytest.mark.parametrize(
    "hallucinated",
    [
        "Ascend at 99 meters per minute.",
        "Make a safety stop at 25 meters for 45 minutes.",
        "Wait 2 hours before flying.",
        "La botella se llena a 999 bares.",
        "Sube a 99 metros/min o 99 m/minuto.",
        "Sube a 99 m/s.",
        "Sube a 30 m / min.",
        "Haz la parada de seguridad a 99-5 m durante 3 min.",
        "Haz la parada de seguridad a 5 m durante 99-3 min.",
        "Espera entre 2 y 12 horas antes de volar.",
        "Descend to 99 feet with 9999 psi.",
        "Hold for 45 seconds at 10 ATA.",
    ],
)
def test_adversarial_es_en_and_range_hallucinations_are_caught(hallucinated):
    chunks = [
        {
            "texto": "Haz una parada de seguridad de 3 min a 5 m. "
            "Velocidad máxima de ascenso 18 m/min. Espera 12 h antes de volar.",
            "metadata": {"corpus": "apuntes"},
        }
    ]
    assert verify(hallucinated, chunks=chunks) == "reintento"


def test_chunk_grounding_rejects_global_constant_absent_from_chunks():
    # 40 m, 100 % y 1 h existen en constantes.jsonl, pero NO en estos chunks del turno.
    chunks = [{"texto": "Haz una parada de seguridad de 3 min a 5 m."}]
    respuesta = "Para a 5 m durante 3 min. Puedes respirar O2 al 100 % hasta 40 m y volar tras 1 h."
    rejected = unverified_pairs(respuesta, CONSTANTES, chunks=chunks)
    assert ("100", "%") in rejected
    assert ("40", "m") in rejected
    assert ("1", "h") in rejected
    assert verify(respuesta, CONSTANTES, chunks=chunks) == "reintento"


def test_chunk_grounding_accepts_verbatim_corpus_pairs_missing_from_constantes():
    # 30 ºC (apuntes) y 60 fsw (manual Navy) no están en constantes.jsonl pero sí en los chunks.
    chunks = [
        {
            "texto": "En agua a 30 ºC basta un traje fino. Decompress at 60 fsw.",
            "metadata": {"contexto": "Referencia de temperatura y paradas a 2.400 m."},
        }
    ]
    assert verify("Con agua a 30 °C y parada a 60 fsw hasta 2400 m.", chunks=chunks) == "ok"


def test_question_numbers_are_allowed_when_echoed():
    chunks = [{"texto": "El agua absorbe el rojo primero y luego el naranja."}]
    question = "¿Por qué se ven los colores apagados a 12 metros de profundidad?"
    assert verify("A 12 m el rojo ya se ha absorbido.", chunks=chunks, question=question) == "ok"
    assert verify("A 40 m el rojo ya se ha absorbido.", chunks=chunks, question=question) == "reintento"


def test_all_verified_and_text_without_numbers_are_ok():
    assert verify("18 m/min, parada de 3 min, espera 12 h", CONSTANTES) == "ok"
    assert verify("Avisa a tu compañero y ascended juntos con calma.", CONSTANTES) == "ok"
