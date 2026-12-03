# Contesto scientifico

I titoli italiano e inglese sono riportati nel [README](README.md). Il perimetro comprende l'intero ecosistema DAGonStar.

## Obiettivo 1 — Principale e obbligatorio

Progettare, implementare e valutare strategie adattive basate sull'IA per la creazione assistita dei workflow e la definizione dei task, considerando anche l'assistente DAGonWeb. Il contributo deve poter sostenere una tesi magistrale autonoma, previa conferma scientifica del relatore.

La direzione da esplorare è una soluzione modulare e riutilizzabile per la creazione adattiva dei workflow, utilizzabile anche indipendentemente dall'interfaccia DAGonWeb. La collocazione della logica resta aperta. Dopo lo studio dell'architettura originale si valuteranno il motore DAGonStar, DAGonWeb e un modulo indipendente.

## Obiettivo 2 — Secondario e opzionale

Studiare l'adattamento durante l'esecuzione dei workflow. La sua attivazione dipende da tempi, risorse e risultati dell'obiettivo 1. I contributi devono essere modulari, valutabili separatamente e potenzialmente integrabili.

## Repository di riferimento

I fork personali pubblici di DAGonStar e DAGonWeb partono dal branch ufficiale `main` di ciascuna repository, concordato con il relatore: `DagOnStar/dagonstar@c5ae84a` e `DagOnStar/DAGonWeb@efcf77b`, rilevati il 3 dicembre 2026. Lo sviluppo pubblico del codice della tesi nei fork è autorizzato. Le modifiche riguarderanno solo le componenti necessarie alla soluzione scelta. Organizzazione e remote sono descritti nel [README](README.md).

DAGonWeb `main` dichiara come dipendenza DAGonStar al commit `f62ceea` (release 3.0.0), diverso dal `main` corrente di DAGonStar. La baseline DAGonWeb usa la configurazione dichiarata. L'ambiente di sviluppo con DAGonStar `c5ae84a` è distinto e la sua compatibilità non è assunta.

## Requisiti scientifici

Rigore, modularità, riproducibilità e potenziale interesse per una pubblicazione. La scelta metodologica rimane aperta. Reinforcement Learning, Contextual Bandits, apprendimento supervisionato e approcci ibridi sono candidati da valutare in funzione del problema, delle evidenze e dei dati disponibili.
