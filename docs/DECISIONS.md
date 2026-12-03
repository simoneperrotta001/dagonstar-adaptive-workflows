# Registro delle decisioni

## Decisioni consolidate il 2 dicembre 2026

| Decisione | Motivazione o provenienza |
|---|---|
| Perimetro scientifico esteso all'ecosistema DAGonStar | La creazione assistita include task e workflow e considera DAGonWeb |
| Obiettivo 1 obbligatorio, obiettivo 2 opzionale | Garantire un contributo autonomo con valutazione separata e possibile integrazione |
| Metodologia aperta | Scegliere l'algoritmo in base al problema e alle evidenze |
| Fork personali di DAGonStar e DAGonWeb a partire da `main` | Confermato con il relatore per entrambe le repository ufficiali. `origin` al fork personale, `upstream` all'ufficiale, branch dedicati ed eventuali pull request verso upstream. Le modifiche dipenderanno dai componenti coinvolti nella soluzione scelta |
| Esempi deterministici e mock iniziali | Riproducibilità e avvio indipendente da servizi LLM |
| Fase limitata alla documentazione | Istruzione esplicita dell'utente, con approvazioni manuali. Superata dall'autorizzazione per step del 3 dicembre 2026 |

## Decisioni approvate il 3 dicembre 2026 (revisione dello Step 16)

| Decisione | Motivazione o provenienza |
|---|---|
| Claude Code sostituisce Codex come ambiente agentico di sviluppo | Istruzione dell'utente. ChatGPT mantiene il coordinamento scientifico |
| Repository privata `dagonstar-adaptive-workflows`, che rimane privata | Coordinamento scientifico, documentazione, benchmark e risultati selezionati |
| Fork annidati nella directory principale, indipendenti ed esclusi da `.gitignore`. Nessun submodule | Versionamenti indipendenti senza la complessità dei submodule. Gli SHA dei fork vanno registrati nei manifest dei risultati e negli export |
| Strategia Git: `main` della repository privata con branch brevi; `main` dei fork replica l'upstream senza contributi propri; sviluppo su branch dedicati secondo le convenzioni upstream | Semplicità proporzionata a un solo autore e compatibilità con l'upstream. GitFlow non adottato |
| Sviluppo pubblico del codice della tesi nei fork autorizzato. Ogni push richiede approvazione | Istruzione dell'utente. Nessun mirror privato, Git bundle o sistema di backup dedicato |
| Identità Git solo locale per ciascuna repository, `user.name` "Simone Perrotta". Email pubblica dei fork da definire nello Step 18 | Divieto di modificare la configurazione Git globale |
| Nessuna installazione di GitHub CLI né GitHub MCP per ora | Git e SSH sono sufficienti. Si evitano integrazioni ridondanti |
| Architettura multi-agente dello Step 16 come punto di partenza, con attivazione graduale dei subagenti. Agent Teams disabilitato inizialmente, non escluso | Costo in token e funzionalità sperimentale |
| Nessuna verifica documentale massiva tramite subagenti | Una singola verifica ha consumato circa 265k token |
| Compattazione automatica nativa. La compattazione manuale non è obbligatoria a ogni milestone | Evitare procedure rigide senza beneficio dimostrato |
| Modalità Manual predefinita. Auto Mode non attivo | Mantenere le approvazioni manuali |
| Nessuna modifica a configurazioni globali di Claude Code o a permessi di sistema | Workstation condivisa |
| Ambienti `venv` con il Python di sistema, senza installare `uv` | Nessuna installazione aggiuntiva |
| CI/CD leggera per la repository privata, da realizzare nello Step 24 | Minuti GitHub Actions limitati per le repository private |
| Numerazione degli Step 14–25 mantenuta | Continuità con la roadmap concordata |
| Baseline DAGonWeb con DAGonStar `f62ceea`, distinta dall'ambiente di sviluppo con DAGonStar `c5ae84a`, la cui compatibilità non è assunta | DAGonWeb `main` dichiara la dipendenza da `f62ceea` |
| Le "Decisioni da concordare" dell'audit riguardano la tesi triennale e sono fuori dal perimetro corrente | L'audit resta invariato. La precisazione è registrata in [ENVIRONMENT.md](ENVIRONMENT.md) |

## Decisioni approvate il 3 dicembre 2026 (revisione dello Step 17)

| Decisione | Motivazione o provenienza |
|---|---|
| Audit originale incluso nella repository privata, con contenuto e SHA-256 invariati. Escluso dagli export automatici verso ChatGPT e dalle repository pubbliche | Contiene informazioni infrastrutturali della workstation, prive di segreti |
| `user.email` locale nella repository privata uguale al valore Git globale esistente. Configurazione globale invariata | Identità solo locale |
| Directory vuote mantenute senza `.gitkeep`, da gestire nello Step 19 | Evitare file segnaposto prima della definizione della struttura |
| Nota nella memoria locale di Claude Code mantenuta. La documentazione versionata resta la fonte ufficiale. Gestione della memoria automatica nello Step 22 | Separare preferenze operative locali e decisioni condivise |
| Primo commit e primo push autorizzati solo per la repository privata | Approvazione esplicita dell'utente |

## Decisioni approvate il 3 dicembre 2026 (Step 15 e Step 18)

| Decisione | Motivazione o provenienza |
|---|---|
| Disattivate le impostazioni dell'account Claude "Location metadata" e "Help improve our AI models" | Step 15, eseguito e confermato dall'utente |
| Fork clonati via SSH in `dagonstar/` e `DAGonWeb/`; `upstream` in HTTPS solo per il fetch, con push URL non valido | Protezione contro push accidentali verso le repository ufficiali |
| `user.email` locale dei fork uguale all'indirizzo GitHub noreply dell'account | Preferenza dell'utente: non esporre l'email personale nei commit pubblici. Indirizzo ricavato dall'ID pubblico dell'account con il formato documentato da GitHub. L'utente ha confermato che coincide con quello delle impostazioni GitHub |
| I divieti espliciti valgono anche per simulazioni e `--dry-run`. Regola aggiunta ad [AGENTS.md](../AGENTS.md) | Nello Step 18 è stato eseguito un `git push --dry-run upstream` nonostante il divieto. Si è fermato localmente senza effetti, ma resta una deviazione |
| Esclusioni locali in `.git/info/exclude` dei fork per file personali di Claude Code, worktree e ambienti virtuali | Non modificare i file ufficiali dei fork |
| Riferimento scientifico iniziale: DAGonStar `c5ae84a`, DAGonWeb `efcf77b` (baseline DAGonWeb con DAGonStar `f62ceea`) | SHA concordati e verificati alla clonazione. Gli aggiornamenti futuri dell'upstream non aggiornano la baseline automaticamente |

## Proposte e punti aperti

- Esplorare una soluzione modulare e riutilizzabile per la creazione adattiva dei workflow, utilizzabile anche indipendentemente dall'interfaccia DAGonWeb. Dopo lo studio dell'architettura originale, valutare la collocazione nel motore DAGonStar, in DAGonWeb o in un modulo indipendente.
- Confermare con il relatore l'autonomia scientifica dell'obiettivo 1 e concordare metriche, baseline e benchmark.
- Destinazione delle future pull request upstream: `main` o `development`.
- Disposizioni istituzionali sull'uso dell'IA, inclusa l'eventuale dichiarazione nei commit pubblici, ed eventuali vincoli sulla pubblicazione scientifica.
- Permessi delle trascrizioni locali di Claude Code, sandbox e funzionalità Claude Code non ancora confermate, da verificare negli step pertinenti.
- Eventuali backend LLM autorizzati, da scegliere in una fase successiva.
