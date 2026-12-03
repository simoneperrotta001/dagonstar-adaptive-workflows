# Architettura da verificare

Repository ufficiali indicate per il successivo studio.

- [DAGonStar](https://github.com/DagOnStar/dagonstar), `main` a `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b`
- [DAGonWeb](https://github.com/DagOnStar/DAGonWeb), `main` a `efcf77b4ebe9dd63debb762349c0c0c57b9f1f29`

Il 3 dicembre 2026 è stata verificata sul remoto, senza checkout, la presenza dei percorsi sotto indicati. Il comportamento resta da riconfermare sui checkout.

| Elemento | Comportamento da riconfermare sui checkout |
|---|---|
| `TaskType.LLM`, `dagon/llm.py` | `LLMTask` invia una singola richiesta a un provider compatibile con OpenAI e salva la risposta nel workflow |
| `TaskType.AGENTIC`, `dagon/agentic/` | `AgenticTask` esegue un ciclo decisionale con budget, strumenti, valutazione, feedback e guardrail |
| Assistente DAGonWeb, `app/agents/` (`assistant.py`, `llm.py`, `tools.py`, `routes.py`) | Modifica e valida una bozza del workflow mediante tool calling. Secondo l'`AGENTS.md` upstream, l'assistente modifica solo bozze e l'utente le applica |
| `examples/llm/`, `examples/agentic/` | Individuare le fixture deterministiche e verificare come eseguirle |

## Elementi verificati sul remoto

- Entrambe le repository hanno un proprio `AGENTS.md` con vincoli per gli agenti, che va rispettato nei fork.
- DAGonStar: test con `unittest`, controlli `ruff` e `mypy` su un insieme definito di file, supporto a Python dalla 3.8 alla 3.13, interoperabilità CWL obbligatoria e metadati FAIR opzionali. La release 3.0 introduce anche `TaskType.META` e `TaskType.VOLUME`. La repository contiene `AUDIT_REPORT_AGENTIC_TASK_2026-11-14.md`, utile allo studio della baseline.
- DAGonWeb: test con `pytest`, migrazioni Alembic, vincoli di accessibilità e GDPR. `app/task_specs.py` è il registro unico dei tipi di task. `requirements.txt` dichiara DAGonStar al commit `f62ceea`.
- Branch upstream: DAGonStar `main`, `development`, `testing`; DAGonWeb `main`, `development` e branch `feature/*`. Le pull request recenti confluiscono in `main`.

## Indicazioni per lo studio

Il relatore ha suggerito lo studio di DAGonWeb e dei tipi di task IA. Registrare SHA, branch, percorsi effettivi e interfacce osservate. Come ipotesi progettuale, valutare un punto di integrazione per la fase di creazione e un'interfaccia distinta per un futuro adattamento in esecuzione. I punti di integrazione dipendono dall'analisi del codice.
