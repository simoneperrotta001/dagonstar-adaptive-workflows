# Stato del progetto

**Aggiornamento:** 3 dicembre 2026  
**Step autorizzati:** 18 approvato, con commit e push delle sole modifiche documentali nella repository privata. Step 19 autorizzato, senza commit o push prima di approvazione.  
**Prossima attività:** Step 19, struttura professionale, branching e worktree.

## Completato

- **Step 15:** disattivate le impostazioni dell'account Claude "Location metadata" e "Help improve our AI models", come confermato dall'utente.
- **Step 17:** primo commit della repository privata `e2895957cfa37bc09ff88c77b8ecb43ae162e410` ("Initialize thesis research workspace") con 13 file. Push di `main` verso `origin` con tracking: SHA locale e remoto coincidenti, working tree pulito, SHA-256 dell'audit invariato.
- **Step 18:**
  - Verificato prima della clonazione che le destinazioni non esistessero e che gli SHA remoti coincidessero con quelli concordati.
  - Clonati via SSH i due fork. Configurato `upstream` in HTTPS con push URL non valido ed eseguito il fetch.
  - Identità solo locale nei fork: `user.name` "Simone Perrotta" e indirizzo GitHub noreply, confermato dall'utente rispetto alle impostazioni GitHub.
  - Deviazione: è stato eseguito un `git push --dry-run upstream` nonostante il divieto. Si è fermato localmente senza effetti. La regola corrispondente è stata aggiunta ad [AGENTS.md](AGENTS.md).
  - Esclusioni locali in `.git/info/exclude` per i file personali di Claude Code, i worktree e gli ambienti virtuali. Nessun file ufficiale dei fork modificato.
  - Letti gli `AGENTS.md` ufficiali. I vincoli rilevanti sono in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Repository

| Repository | Percorso | Branch e tracking | HEAD |
|---|---|---|---|
| `simoneperrotta001/dagonstar-adaptive-workflows` (privata) | `.` | `main` → `origin/main` | Commit di consolidamento dello Step 18 ("Configure DAGonStar and DAGonWeb development forks") successivo a `e289595` |
| `simoneperrotta001/dagonstar`, upstream `DagOnStar/dagonstar` | `dagonstar/` | `main` → `origin/main` | `c5ae84a22c2791c61fd54c9d003076f3ef67dd6b` |
| `simoneperrotta001/DAGonWeb`, upstream `DagOnStar/DAGonWeb` | `DAGonWeb/` | `main` → `origin/main` | `efcf77b4ebe9dd63debb762349c0c0c57b9f1f29` |

In entrambi i fork HEAD, `origin/main` e `upstream/main` coincidono, senza divergenze, e il working tree è pulito. Branch upstream disponibili: DAGonStar `development` e `testing`; DAGonWeb `development` e `feature/dagonstar-3.0-meta-volume`.

## Verifiche

- La repository privata ignora `dagonstar/` e `DAGonWeb/` tramite `.gitignore` e non traccia alcun file dei fork.
- Un tentativo di push verso `upstream` fallisce localmente, senza contatti di rete. La prova è stata eseguita con `--dry-run`.
- Le esclusioni locali sono state verificate con `git check-ignore`.
- La repository della tesi triennale è invariata. Configurazione Git globale invariata.
- Nessuna dipendenza installata, nessun ambiente creato, nessun test eseguito.

## Decisioni e motivazioni

- Le decisioni dello Step 15 e dello Step 18 sono registrate in [docs/DECISIONS.md](docs/DECISIONS.md).
- La baseline DAGonWeb usa DAGonStar `f62ceea`, la versione dichiarata. L'ambiente integrato di sviluppo con DAGonStar `c5ae84a` resta distinto e la sua compatibilità non è assunta.

## Punti aperti e approvazioni

- Registrare nel prossimo aggiornamento lo SHA verificato del commit di consolidamento dello Step 18.
- Destinazione delle future pull request upstream, disposizioni istituzionali sull'uso dell'IA, vincoli sulla pubblicazione scientifica, conferma del relatore sull'obiettivo 1.
- Allo Step 19: directory vuote, branch di sviluppo e worktree.
