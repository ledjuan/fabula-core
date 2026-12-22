# ORZZ Core Community Edition

Motore Python modulare per workflow basati su requisiti ed evidenze, versione preliminare 0.1.0. Il risultato deve superare controlli deterministici e due revisioni distinte prima di sbloccare le dipendenze; le correzioni sono limitate e l'eventuale approvazione riguarda il contenuto preciso del candidato.

```sh
python3 -m orzz_core examples/workflow.json
python3 -m unittest discover -s tests -v
```

La demo usa soltanto dati sintetici e revisori Python a regole, non modelli generativi. Il primo candidato viola tre requisiti; il secondo li soddisfa. Non occorrono connessione, chiavi o crediti. I moduli consentono di riusare lo stesso motore con adattatori registrati esplicitamente e manifest JSON differenti.

La Community Edition è un progetto autonomo con codice originale; le risorse private ORZZ non sono incluse. Non è una piattaforma AI completa né una sandbox: l'operatore resta responsabile di autorizzazioni, componenti esterni e autenticazione. Il report contiene dati del candidato e va trattato come tale.

Manuale, esempi, limiti e procedura di contribuzione nel [README principale](README.md).
