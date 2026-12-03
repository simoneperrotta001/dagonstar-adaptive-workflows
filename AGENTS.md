# Istruzioni per gli agenti

Prima di ogni attività leggi questo file, [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md), [STATUS.md](STATUS.md) e [docs/DECISIONS.md](docs/DECISIONS.md). Consulta gli altri documenti solo quando pertinenti. Nei fork `dagonstar/` e `DAGonWeb/` rispetta anche l'`AGENTS.md` della repository.

## Ruoli

- ChatGPT supporta ricerca scientifica, progettazione, revisione e analisi critica.
- Claude Code analizza il codice reale, implementa, esegue test, fa debugging e conduce esperimenti.
- La documentazione versionata in questa repository è la fonte di riferimento condivisa. ChatGPT la riceve tramite esportazioni selettive e deterministiche, non tramite accesso diretto.

## Repository

- `dagonstar-adaptive-workflows`: repository privata di coordinamento scientifico. Deve restare privata.
- `dagonstar/` e `DAGonWeb/`: fork pubblici, clonati nella directory principale, con versionamento indipendente ed esclusi da questa repository tramite `.gitignore`. Il loro `main` replica l'upstream e non riceve contributi propri. Lo sviluppo avviene su branch dedicati.

## Documentazione

Dopo ogni attività significativa aggiorna STATUS.md con data, obiettivo, attività completate, file modificati, repository/branch/commit interessati, test ed esiti, decisioni motivate, problemi aperti, prossima attività e approvazioni necessarie. Aggiorna gli altri documenti quando pertinente, senza duplicare contenuti. Distingui fatti verificati, ipotesi, proposte e decisioni approvate. Usa l'italiano per la documentazione interna e le convenzioni upstream per codice, commenti, commit e documentazione a esso destinata.

## Autorizzazioni e vincoli

- Esegui solo lo step autorizzato esplicitamente dall'utente e indicato in STATUS.md. Mantieni la modalità di approvazione manuale.
- Rispetta rigorosamente i divieti espliciti, anche quando un'operazione sembra innocua: simulazioni, `--dry-run` e verifiche alternative rientrano nel divieto. In caso di dubbio chiedi prima di agire.
- Commit, push, merge e pull request richiedono approvazione esplicita.
- Senza autorizzazione esplicita è vietato: modificare le repository della tesi triennale; modificare ambienti Python o Conda esistenti; installare software o dipendenze globali; usare `sudo`; modificare driver NVIDIA, CUDA o configurazioni di sistema; terminare processi altrui; modificare configurazioni Git globali o configurazioni globali degli agenti.
- Non leggere, esportare o pubblicare credenziali, segreti, dati personali o informazioni infrastrutturali non necessarie. Non pubblicare risultati scientifici inediti senza autorizzazione.
- I servizi LLM esistenti della workstation sono esclusi da ogni uso, interrogazione, modifica e arresto.
- Preserva integralmente il report di audit originale della workstation.
