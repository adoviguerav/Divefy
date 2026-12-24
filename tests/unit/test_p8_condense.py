"""Unit — p8_condense: turno 1 sin red (offline MLX) y fallback ante respuesta vacía."""

from types import SimpleNamespace

from divefy.pipeline import p8_condense


def test_empty_history_returns_question_without_calling_gemini(monkeypatch):
    def boom():
        raise AssertionError("turno 1 no debe construir ni llamar al cliente Gemini")

    monkeypatch.setattr(p8_condense, "_cliente", boom)
    pregunta = "¿A qué velocidad máxima puedo ascender?"
    assert p8_condense.condense([], pregunta) == pregunta


def test_empty_gemini_output_falls_back_to_original_question(monkeypatch):
    fake_client = SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **kwargs: SimpleNamespace(text="   "))
    )
    monkeypatch.setattr(p8_condense, "_cliente", lambda: fake_client)
    pregunta = "¿Y a 30 metros?"
    assert p8_condense.condense([("¿Parada de seguridad?", "3 min a 5 m.")], pregunta) == pregunta
