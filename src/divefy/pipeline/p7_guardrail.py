"""Fase 7 — Guardarraíl numérico determinista (chunk-grounded, ES+EN, rangos).

`extract_pairs()` extrae cada par número+unidad (incluidos ambos extremos de rangos
como `99-5 m`, `entre 2 y 12 horas`, `from 3 to 5 minutes`), normaliza variantes
ES/EN y formatos numéricos (`10.3` == `10,3`, `18.0` == `18`, `2.400` == `2400`).

`verify()` y `unverified_pairs()` comprueban que cada par de la respuesta aparece:
- en los `chunks` recuperados de ese turno cuando `chunks` se pasa (ruta de
  producción en `p7_generate.answer()`), impidiendo que cifras válidas de otro
  concepto se cuelen y evitando falsos rechazos de cifras reales del corpus;
- o en `constantes` cuando `chunks is None` (compatibilidad con tests unitarios y
  de aceptación que prueban la chuleta aislada).
"""

from decimal import Decimal, InvalidOperation
import re

# Variante escrita → unidad canónica. Las compuestas ("metros por minuto",
# "meters per minute", "m/min") se ordenan por longitud descendente en el regex
# para que "18 m/min" no se quede en "18 m".
_VARIANTES_UNIDAD = {
    "m/min": (
        "m/min",
        "metros/min",
        "metros/minuto",
        "m/minuto",
        "metros por minuto",
        "m por minuto",
        "meters per minute",
        "metres per minute",
        "meters/min",
        "metres/min",
        "meters/minute",
        "metres/minute",
    ),
    "fsw/min": ("fsw/min", "fsw por minuto", "fsw per minute"),
    "ft/min": (
        "ft/min",
        "fpm",
        "feet per minute",
        "pies por minuto",
        "pies/min",
        "ft por minuto",
        "ft per minute",
    ),
    "m/s": (
        "m/s",
        "metros/s",
        "metros por segundo",
        "m por segundo",
        "meters per second",
        "metres per second",
    ),
    "bar/min": (
        "bar/min",
        "bares/min",
        "bar por minuto",
        "bares por minuto",
        "bar per minute",
        "bars per minute",
    ),
    "fsw": ("fsw",),
    "ft": ("ft", "feet", "foot", "pies", "pie"),
    "m": ("m", "metros", "metro", "meters", "meter", "metres", "metre"),
    "min": ("min", "mins", "minutos", "minuto", "minutes", "minute"),
    "h": ("h", "hs", "hrs", "hr", "horas", "hora", "hours", "hour"),
    "s": ("s", "seg", "segs", "segundos", "segundo", "seconds", "second", "secs", "sec"),
    "bar": ("bar", "bares", "bars"),
    "psi": ("psi",),
    "atm": (
        "atm",
        "ata",
        "atmósferas",
        "atmósfera",
        "atmosferas",
        "atmosfera",
        "atmospheres",
        "atmosphere",
    ),
    "%": ("%", "por ciento", "percent", "per cent"),
    "ºC": ("ºc", "°c"),
    "ºF": ("ºf", "°f"),
}

_CANONICA = {
    variante.lower(): canonica
    for canonica, variantes in _VARIANTES_UNIDAD.items()
    for variante in variantes
}


def _unit_pattern(variante: str) -> str:
    # Permite espacios opcionales alrededor de '/' ("30 m / min" -> "m/min").
    return re.escape(variante).replace(r"/", r"\s*/\s*")


_ALTERNATION = "|".join(
    _unit_pattern(v) for v in sorted(_CANONICA, key=len, reverse=True)
)
_NUM = r"\d+(?:[.,]\d+)*"
_RANGE_SEP = r"(?:[-–—±]|a|y|o|to|and|or)"
_RE_PAR = re.compile(
    rf"(?<![\w/,.])"
    rf"(?:({_NUM})\s*{_RANGE_SEP}\s*)?"
    rf"({_NUM})\s*({_ALTERNATION})"
    rf"(?![\w/º°%]|\s*/)",
    re.IGNORECASE,
)

_RE_THOUSANDS_DOT = re.compile(r"^\d{1,3}(?:\.\d{3})+$")
_RE_THOUSANDS_COMMA = re.compile(r"^\d{1,3}(?:,\d{3})+$")


def _canonical_unit(raw_unit: str) -> str:
    normalized = re.sub(r"\s*/\s*", "/", raw_unit.strip().lower())
    return _CANONICA.get(normalized, raw_unit.strip())


def _numero_canonico(numero: str) -> str:
    """Normaliza separadores de miles (`2.400`, `2,400` -> `2400`), ceros decimales
    sobrantes (`18.0` -> `18`) y usa coma decimal (`10.3` -> `10,3`)."""
    raw = numero.strip()
    if _RE_THOUSANDS_DOT.match(raw):
        raw = raw.replace(".", "")
    elif _RE_THOUSANDS_COMMA.match(raw):
        raw = raw.replace(",", "")
    else:
        raw = raw.replace(",", ".")

    try:
        dec = Decimal(raw).normalize()
        # Decimal("100").normalize() -> Decimal("1E+2"); format(..., "f") evita notación científica.
        text = format(dec, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text.replace(".", ",")
    except InvalidOperation:
        return numero.replace(".", ",")


def extract_pairs(texto: str) -> list[tuple[str, str]]:
    """Pares (número canónico, unidad canónica) presentes en el texto, en orden."""
    pairs: list[tuple[str, str]] = []
    for first_num, second_num, raw_unit in _RE_PAR.findall(texto):
        unit = _canonical_unit(raw_unit)
        if first_num:
            pairs.append((_numero_canonico(first_num), unit))
        pairs.append((_numero_canonico(second_num), unit))
    return pairs


def _allowed_pairs(
    constantes: list[dict] | None = None,
    chunks: tuple[dict, ...] | list[dict] | None = None,
    question: str = "",
) -> set[tuple[str, str]]:
    if chunks is not None:
        allowed: set[tuple[str, str]] = set()
        for chunk in chunks:
            text = chunk.get("texto") or ""
            ctx = (chunk.get("metadata") or {}).get("contexto") or ""
            allowed.update(extract_pairs(f"{ctx}\n{text}" if ctx else text))
        if question:
            allowed.update(extract_pairs(question))
        return allowed

    allowed = {
        (_numero_canonico(str(fila["numero"])), _canonical_unit(str(fila["unidad"])))
        for fila in (constantes or ())
    }
    if question:
        allowed.update(extract_pairs(question))
    return allowed


def unverified_pairs(
    respuesta: str,
    constantes: list[dict] | None = None,
    *,
    chunks: tuple[dict, ...] | list[dict] | None = None,
    question: str = "",
) -> list[tuple[str, str]]:
    """Devuelve los pares (número, unidad) de la respuesta que no están soportados."""
    allowed = _allowed_pairs(constantes=constantes, chunks=chunks, question=question)
    return [par for par in extract_pairs(respuesta) if par not in allowed]


def verify(
    respuesta: str,
    constantes: list[dict] | None = None,
    *,
    chunks: tuple[dict, ...] | list[dict] | None = None,
    question: str = "",
) -> str:
    """`ok` si todo par número+unidad de la respuesta está soportado;
    `reintento` si hay alguno sin soporte."""
    return "reintento" if unverified_pairs(respuesta, constantes, chunks=chunks, question=question) else "ok"
