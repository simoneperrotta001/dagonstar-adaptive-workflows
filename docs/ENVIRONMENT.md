# Ambiente

Workspace su una workstation condivisa, usata tramite VS Code Remote SSH.

## Risorse

Un audit in sola lettura della workstation del 2 dicembre 2026 riporta una RTX 4080 SUPER con 16 GB nominali di VRAM condivisa con altri processi, 12 CPU logiche, 46 GiB di RAM e 504 GiB di disco disponibili al campionamento. Tre installazioni PyTorch hanno superato una prova CUDA minima. Il compilatore di sistema è CUDA 12.0 e il driver riporta supporto fino a CUDA 13.2. Il 3 dicembre 2026 risultavano disponibili 36 GiB di RAM e 479 GiB di disco. Tutte le misure sono puntuali.

Le "Decisioni da concordare" dell'audit riguardano la pipeline storica della tesi triennale, che non coincide con il fork della tesi magistrale. Sono fuori dal perimetro corrente. L'audit resta invariato.

## Strumenti

| Strumento | Stato verificato il 3 dicembre 2026 |
|---|---|
| Claude Code | Estensione VS Code ufficiale, autenticazione Claude Pro. CLI non presente nel `PATH` |
| Git | 2.43.0. Autenticazione SSH GitHub funzionante. L'identità è configurata solo localmente in ciascuna repository: email globale nella repository privata, indirizzo GitHub noreply nei fork pubblici |
| Python | `python3` 3.12 di sistema. Gli ambienti della tesi useranno `venv` dentro le repository |
| Docker | Presente. Permessi d'uso non verificati |
| Node.js | Assente. Il controllo JavaScript della CI di DAGonWeb non è eseguibile localmente |
| GitHub CLI, `uv` | Non installati per decisione |

Privacy dell'account Claude (Step 15): "Location metadata" e "Help improve our AI models" sono disattivate.

## Vincoli

Le repository della tesi triennale, gli ambienti Python e Conda esistenti, driver e toolkit sono da preservare. I servizi LLM esistenti sono esclusi da uso, interrogazione, modifica e arresto. La prima fase userà esempi deterministici e mock. Una seconda workstation o altri backend autorizzati potranno essere valutati in seguito. Le specifiche riproducibili degli ambienti andranno in `environments/`.
