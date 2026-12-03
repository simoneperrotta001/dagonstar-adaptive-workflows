# Stato del progetto

**Aggiornamento:** 3 dicembre 2026  
**Step autorizzato:** 17, inizializzazione della repository privata. Primo commit e primo push autorizzati solo per questa repository.  
**Obiettivo corrente:** completare lo Step 17 con il primo commit (`Initialize thesis research workspace`) e il push di `main` verso `origin`. L'esito del push e la corrispondenza degli SHA vanno verificati dopo l'operazione e registrati nel prossimo aggiornamento di questo file.

## Completato

- Step 16: piano di migrazione a Claude Code revisionato con ChatGPT e approvato con precisazioni, registrate in [docs/DECISIONS.md](docs/DECISIONS.md).
- Step 17:
  - Verificato due volte che il remoto privato fosse vuoto: prima dell'inizializzazione e prima del commit.
  - Inizializzata la repository Git locale con branch `main`, identità locale (`user.name` "Simone Perrotta", `user.email` uguale al valore globale) e remote `origin` verso la repository privata.
  - Verificato con `git check-ignore` che `.gitignore` escluda fork annidati, ambienti locali, credenziali, configurazioni personali e output grezzi, lasciando tracciabili `.claude/settings.json`, `CLAUDE.md` e le fixture di benchmark.
  - Aggiornate la documentazione e `AGENTS.md`: migrazione da Codex a Claude Code, nuovo percorso, autorizzazione per step e vincoli preservati.
  - Aggiornato `.gitignore`: file locali di Claude Code, `/exports/` e directory dei dati ancorate alla radice.
  - Integrità dell'audit verificata prima e dopo le operazioni. Scansione dei file candidati completata.

## File e riferimenti Git

- Modificati `AGENTS.md`, `README.md`, `PROJECT_CONTEXT.md`, `STATUS.md`, `.gitignore`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/ENVIRONMENT.md`, `docs/ARCHITECTURE.md`, `docs/BASELINE.md` e `docs/EXPERIMENTS.md`. Invariati `docs/LITERATURE.md` e l'audit originale.
- Repository privata: `simoneperrotta001/dagonstar-adaptive-workflows`, branch `main`. Il primo commit comprende i 13 file documentali e di configurazione concordati, audit incluso.
- Riferimenti upstream rilevati senza checkout: `DagOnStar/dagonstar@c5ae84a` e `DagOnStar/DAGonWeb@efcf77b`. I fork personali hanno solo `main`, allineato a questi SHA. I fork non sono ancora clonati.

## Verifiche

- SHA-256 dell'audit `de92cfeddcae1a5f2966c07133b77896629ca16cfadc84b73f25467ba3d72319`, identico prima e dopo le operazioni.
- Scansione dei file candidati per chiavi, token, chiavi private, IP ed email: nessuna corrispondenza oltre ai pattern di `.gitignore` e alle occorrenze descrittive della parola "token". Nessun link Markdown locale interrotto.
- L'audit contiene hostname, nome utente, percorsi della home, PID, versioni di driver e nomi di altri ambienti locali, ma nessun segreto. Il suo inserimento nella repository privata è approvato. È escluso dagli export verso ChatGPT e dalle repository pubbliche.
- Nessun test applicativo o esperimento eseguito.

## Decisioni e motivazioni

- Le decisioni approvate il 3 dicembre 2026 sono registrate in [docs/DECISIONS.md](docs/DECISIONS.md). La roadmap degli Step 14–25 è in [docs/ROADMAP.md](docs/ROADMAP.md).
- Le directory vuote `research/`, `results/` ed `environments/` non sono versionate e restano senza `.gitkeep` fino allo Step 19.
- La memoria automatica locale di Claude Code non è una fonte condivisa. La sua gestione è rinviata allo Step 22.

## Punti aperti e approvazioni

- Registrare l'esito verificato del push e lo SHA del primo commit nel prossimo aggiornamento.
- Destinazione delle future pull request upstream, disposizioni istituzionali sull'uso dell'IA, vincoli sulla pubblicazione scientifica, email pubblica dei fork (Step 18).
- Confermare con il relatore la sufficienza scientifica dell'obiettivo 1. Restano aperti baseline, metriche e strategia adattiva.
- Prossima attività dopo commit e push: Step 18, clonazione dei fork e configurazione di `origin`/`upstream`, previa autorizzazione.
