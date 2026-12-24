# Divefy

Copiloto conversacional de seguridad en buceo: una interfaz web local (HTML/CSS/JS servido desde Python stdlib) que responde en ES/EN apoyándose solo en un corpus verificado (US Navy Diving Manual Rev 7 + apuntes PADI propios), construido sobre un banco de experimentos que mide cada pieza del RAG y cada modelo contra un examen propio.

## Función core

Chat RAG con grounding estricto + banco de experimentos que compara técnicas × modelos × corpus para encontrar la config de máxima calidad (y ver si un modelo local pequeño alcanza a los de API).

## Stack

- Python ≥3.12 con **uv** (`uv sync`, `uv run pytest`).
- LangChain como librería (sin LangGraph). Chroma como vectorstore (embebido, colección por config).
- Modelos locales vía **mlx-lm** (Mac Apple Silicon); API vía SDK (`langchain-anthropic`). Modelos del grid: Sonnet 5, Haiku 4.5, Qwen 3.5 9B/4B.
- Embeddings: Qwen3-Embedding-8B Q8_0 vía Ollama (base ganadora) · BGE-M3 (alternativa ligera) · Qwen3-Embedding-0.6B · OpenAI text-embedding-3-large. Reranker: `bge-reranker-v2-m3`.
- Enriquecedor de índice y condensador multi-turno: Gemini Flash Lite (`gemini-3.1-flash-lite`). Juez de evals: council de 3 modelos vía `deepeval`. Ambos fuera de la ablación.
- Observabilidad: LangSmith. Chat: interfaz web local (HTML/CSS/JS sencillo servido desde Python).

## Estructura

```
src/divefy/
  config.py          # RetrievalConfig y RECETA_GANADORA
  __main__.py        # ÚNICO entrypoint (`python -m divefy`): API + precarga + navegador
  api.py             # API local stdlib: GET / · /api/options · POST /api/chat · /api/warmup
  chat.py            # lógica de un turno (run_turn_full) y precarga; solo librería
  static/index.html  # la página (HTML/CSS/JS, un fichero, sin framework)
  prompts/           # prompts versionados (generation_v2, condense_v1, judge_v3...)
  pipeline/          # un módulo por fase, prefijo pN_ para que el orden se vea en `ls`:
                     # p1_ingest → p2_chunking → p3_enrich → p4_indexing/p4_vectorstore →
                     # p5_retrieve → p6_rerank → p7_generate/p7_guardrail → p8_condense
  evals/             # retrieval_evaluator.py + llm_evaluator.py + judge.py + results_table.py
  llm/               # fachada (__init__.py) sobre api.py (Anthropic) + mlx_backend.py (MLX local)
data/raw/            # fuentes: navy-diving-manual-rev7.pdf + apuntes-buceo.md (NO regenerables)
data/processed/      # salida de ingesta/chunking/enriquecimiento (versionada para instalar sin re-parsear)
data/chroma/         # colecciones Chroma (construidas en local, gitignored)
data/guardrail/      # chuleta de constantes de seguridad (constantes.jsonl)
data/eval/           # golden dataset (el examen), etiquetas y cachés del eval
results/             # una fila de métricas por config, nunca se sobreescriben
docs/                # idea original, limitaciones hardware, modelo de datos
.claude/plans/       # PRD.md y EXPERIMENTOS.md (locales, gitignored)
```

## Reglas inmutables

1. **El golden dataset NUNCA se indexa** (`data/eval/golden.jsonl`): es el examen. Los evaluadores usan solo `uso=eval` (84 preguntas).
2. **PADI manda** en conflictos doctrinales con el manual Navy; se citan ambos cuando difieren.
3. **Números de seguridad textuales del corpus, jamás traducidos ni parafraseados**; todo número emitido pasa el guardarraíl determinista o se convierte en abstención.
4. **Sin soporte en el corpus → abstención plantilla**, nunca generación sin grounding.
5. Las decisiones de diseño pasan por Adolfo antes de escribirse; el PRD refleja lo decidido, no propuestas.
6. Los brazos del grid ya están cerrados en `.claude/plans/EXPERIMENTOS.md` — no añadir técnicas nuevas sin dato que lo justifique (los descartes tienen motivo escrito).

## Glosario

- **Golden**: las 186 Q-A del curso PADI (84 eval / 102 repaso). Examen, no corpus.
- **Evaluadores**: `retrieval_evaluator` (búsqueda, F5) y `llm_evaluator` (generación, F7); una config → una fila de métricas versionada. (Antes "el corrector".)
- **Receta**: combinación corpus + tope + extras + embedding + búsqueda (+rerank). La colección Chroma lleva su nombre canónico `corpus-tope-extras-embedding`.
- **Una cosa cada vez**: cambiar una sola dimensión respecto a la receta base y medir; nunca el cruce completo. (Antes llamado "fija-y-barre".)
- **section_id**: identificador estable de sección (`9-3.2`, `fichero#sección`) — las etiquetas del eval y el recall@k dependen de él.

## Referencias

- `docs/modelo-datos.md` — contrato de datos del pipeline: entidades, esquema de la fila de Chroma, invariantes. Los JSONL son el system of record; cada colección es vista materializada regenerable.
- `.claude/plans/PRD.md` — el plan completo, §7 con las 9 fases cerradas (orden de decisión = orden de implementación).
- `.claude/plans/EXPERIMENTOS.md` — cuaderno de laboratorio: base, variantes, resultados, descartes con motivo.
- Reglas universales (testing, security, git…) en `~/.claude/rules/`, cargadas por el CLAUDE.md global.
