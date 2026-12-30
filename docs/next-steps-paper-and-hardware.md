<!-- Migrado desde vault antiguo (Adovi's Brain). Nota: Fase 9 y guardarraíl ya cerrados en EXPERIMENTOS.md (sep 2026); lo pendiente aquí es el ángulo de paper (Diving and Hyperbaric Medicine), hardware edge/voz y post-training. -->


## pasarle todo esto a tu modelo de confianza y que con lo que ya hay en el propio repo, haga dos cosas

1. auditoría del código actual
2. plan ordenado por mayor ROI para este proyecto, teniendo en cuenta tus objetivos y lo que se puede conseguir siendo 10x ambiciosos. tmabién que tenga en cuenta eesta lista de brainstorming de cosas a ahcaer y lo que está en el repo
   
   
   
	- fine tuning de un modelo aquí? para mejorar para temas de buceo? o que. por probar? rentaría yo creo probar a hacerun lora o algo. o un distil o un weight space programming. 
	- creo que el própxoimo paso realmente es llevarlo a un hardware que podría llevarse en una misión de buceo. no crees? que podríamos llevar? es decir, en ordenador todo está solved, es optimización. la idea es atacar el probelma que no lo está. el hardware primero vaya
	- los steps [[qué comprar hardware inferencia IA edge]] 
	- Gus me dijo: esto podría ser un producto, se lo vendería a empresas de buceo: 
	- ver el proyecto de buceo y aplicar el método de investigación, a ver que puedo sacar de ahi para publicar.
	-  ver como se podría incorporar debajo del agua. solo hay que resolver dos cosas:
		  - voice to pc --> con máscara de aire bien, con lo de snorkel un modelo de speech enhancement? que mejore el audio antes de speech to text?
		  - pc to ear --> conducción osea, creo que se puede


3. **Búsqueda de antecedentes** en PubMed y Google Scholar ("large language model" + diving / decompression / scuba). Si aparece algo igual, ajustamos el ángulo antes de escribir una línea.
4. **Leer las instrucciones para autores de _Diving and Hyperbaric Medicine_**: formato, extensión, tipo de artículo y si aceptan preprints en arXiv (no lo he comprobado).
5. **Cerrar la fase 9** del repo: la tabla completa de configuraciones.
6. **Medir el guardarraíl**: tasa de cifras inseguras con y sin él, por modelo, y precisión/recall de la abstención.
7. **Ampliar el examen** con preguntas fuera del corpus, de cálculo y con cifras trampa.
8. **Conseguir un instructor o médico de buceo** que revise un subconjunto de respuestas y etiquetas; eso te da la validación humana del juez y un coautor del dominio.
9. **Escribir el paper** y subirlo.

es deci,r quiero aprovechar este proyecto para: conseguir pbulciar resutlados qeu vaya cosechando y para construir algo real e innovador para el mundo del buceo. 

al mismo tiempo, aprneder aquello que ya he empezado a ver en tricorder desde primeros principios. desde el hardware, memoria, runtimes, kernels hasta como aprovechar o mdoficiar esto para los modelos. para ello ahbrìa que ver qué he ido guardando en la parte de inferencia de modelos y estudiarlo desdde los principios o fundamentos, con el método de learning path skill creo. sería aprender los fundamentos, reorgnizar apunte sy ahcer el proyecto en si


---

## SOTA, datos de mortalidad, licencias NOAA y arquitectura edge sin LLM (migrado de `proyectos.md`)

### Estado del arte (agosto 2026)
- **Corta distancia:** máscara integral + conducción ósea ya es estándar funcional — `Talky-Divy` de `52 Hertz` (defensa francesa) sustituye la boquilla del regulador y transmite vibraciones por dientes/mandíbula al oído interno.
- **Larga distancia:** módems acústicos `JANUS` (estándar OTAN, hasta 28 km) en buceo militar/comercial. Cuello de botella = ancho de banda (el MIT trabaja en compresión agresiva para AUVs) → cualquier IA corre 100 % local.
- **Tendencia hardware:** ordenadores de buceo integrando sensores biométricos (HRV, temperatura, esfuerzo) para ajustar descompresión según la respuesta real del cuerpo.

### Datos de mortalidad y lesiones en buceo
~90 % de las muertes vienen de error del buceador, no de fallo de equipo (sin aire y pánico son el disparador; el ascenso descontrolado es el mecanismo que mata):

| Causa | Peso |
| --- | --- |
| Ascenso rápido / emergencia | 31 % mecanismos de lesión, 26 % muertes, **96 % de los AGE** |
| Problemas cardíacos | 15 % desencadenantes, ~25 % muertes, 45 % en > 40 años |
| Quedarse sin aire | 14 % desencadenantes |
| Asfixia (resultado final) | 33 % lesiones incapacitantes |

### Licencias de corpus NOAA
- **US Navy Diving Manual Rev 7:** dominio público oficial gratuito.
- **NOAA Diving Manual 4.ª ed. (2001):** dominio público confirmado (`archive.org`, Public Domain Mark; le faltan apéndices pero física y procedimientos no caducan).
- **NOAA Diving Manual 6.ª ed. (2017):** ~$116 (Best Publishing, editorial privada) — útil como capa privada de calidad, no redistribuible limpiamente sin revisar.

### Arquitectura edge de baja latencia (cero LLM en ruta crítica — «RAG sobre preguntas / recuperación asimétrica»)
- **Problema:** recuperación asimétrica (pregunta y respuesta no comparten vocabulario).
- **Diseño:** indexar pares Q-A curados y buscar pregunta contra pregunta (HyPE precomputado offline), sin capa generativa en ruta crítica (latencia mínima + cero alucinación), embeddings locales cuantizados pequeños (tipo MiniLM multilingüe), índice en memoria (exacto/HNSW) sin cross-encoder reranker, caché de consultas frecuentes e interfaz de preguntas seleccionables rankeadas por contexto (profundidad, tiempo, presión). Medir siempre latencia **p50 y p95 en hardware objetivo**.
- **Ángulo de contenido:** *«Me saco el Open Water construyéndome mi copiloto de buceo con IA»*.
