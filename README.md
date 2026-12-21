# SWOS Forge

**🇬🇧 [English](#overview)** | **🇮🇹 [Italiano](#panoramica)**

---

### Overview

**SWOS Forge** is a Python (Tkinter) application for editing `.car` career save files from both **Sensible World of Soccer United** (JSON format) and **Sensible World of Soccer 96/97** (binary format). It automatically detects the save format when opening a file.

It allows you to modify the following:

**Managed team**
- Edit **Home & Away kits** with live preview, including a **Swap Home / Away** button (supports all 50 colours and 10 shirt patterns in SWOS United, and the classic 4 styles / 10 colours in SWOS 96/97)
- Set the **bank balance** to a specific amount or pick from presets (up to €100,000,000)
- **Reset transfer totals** (buys, sales, and season transfer slots)

**Players**
- Edit **shirt number** (`1–99`) with duplicate detection, plus a one-click **Fix duplicate #** action
- Edit **abilities** (`PA`, `VE`, `HE`, `TA`, `CO`, `SP`, `FI` from `0` to `7`)
- Edit **health status** (injuries) and heal the whole squad at once (**Set all players fit**)
- Edit **disciplinary status** (cards and suspensions per competition) and clear all cards/bans at once (**Remove all players cards**)
- Edit **nationality**, **role** (`G`, `RB`, `D`, `LB`, `RW`, `M`, `LW`, `A`), **value**, **form** (`-102..100`) & **In-Form** status (with live actual-value preview), and **appearance** (skin tone and hair)
- **Search, filter, and sort** the squad table by name, shirt number, position, status, nation, in-form flag, or minimum skill sum

![Screenshot](screenshot.png)

**Safety & workflow**
- **Undo / Redo** (`Ctrl+Z` / `Ctrl+Y`) for every edit
- **Change preview & warnings** before saving
- **Automatic backups** beside the edited file (`NAME.bak` for the original file + rotating `NAME.prev1.bak`..`NAME.prev3.bak`)
- Optional drag-and-drop support if `tkinterdnd2` is installed (`pip install tkinterdnd2`)
- **Command-line tools** (`info`, `check`, `set-balance`, `fit-all`, `clear-cards`, `selftest`)

The app was initially developed with vibe coding and refined manually. It is not compiled yet: Python 3 must be installed on your operating system. Contributions to improve and expand it are welcome!

#### Usage

Run the graphical editor:
```bash
python SWOSForge_3.0.py
```
Or pass a `.car` file directly:
```bash
python SWOSForge_3.0.py path/to/SAVE.CAR
```

#### Installing Python

To run SWOS Forge, you need **Python 3.8+** (with Tkinter) installed on your system:

- **Windows**: Download the official installer from [python.org/downloads](https://www.python.org/downloads/) and run it. **Important:** check **"Add Python to PATH"** during installation.
- **macOS**: Download the installer from [python.org/downloads](https://www.python.org/downloads/) and run the `.pkg` file, or install via Homebrew with `brew install python`.
- **Linux**: Install Python 3 and Tkinter via your package manager (e.g. `sudo apt install python3 python3-tk` on Ubuntu/Debian).

Verify the installation by opening a terminal or command prompt and running `python --version` (Windows) or `python3 --version` (macOS/Linux).

---

### Panoramica

**SWOS Forge** è un'applicazione Python (Tkinter) per modificare i file di salvataggio carriera `.car` di **Sensible World of Soccer United** (formato JSON) e **Sensible World of Soccer 96/97** (formato binario). Il programma riconosce automaticamente il formato del file all'apertura.

L'applicazione consente di modificare i seguenti elementi:

**Squadra**
- Modificare le **divise (casa e trasferta)** con anteprima grafica e pulsante **Swap Home / Away** (supporta tutti i 50 colori e i 10 pattern di SWOS United, oltre ai 4 stili e 10 colori classici di SWOS 96/97)
- Impostare il **budget** a un importo specifico o sceglierlo dai preset (fino a 100.000.000 €)
- **Azzerare i contatori dei trasferimenti** (acquisti, cessioni e slot stagionali)

**Giocatori**
- Modificare il **numero di maglia** (`1–99`) con controllo anti-doppioni e pulsante **Fix duplicate #** per sistemare automaticamente eventuali numeri duplicati
- Modificare le **abilità** (`PA`, `VE`, `HE`, `TA`, `CO`, `SP`, `FI` da `0` a `7`)
- Modificare lo **stato di salute** (infortuni) e guarire l'intera rosa con un clic (**Set all players fit**)
- Modificare la **situazione disciplinare** (cartellini e squalifiche per competizione) e azzerare tutto con un clic (**Remove all players cards**)
- Modificare **nazionalità**, **ruolo** (`G`, `RB`, `D`, `LB`, `RW`, `M`, `LW`, `A`), **valore**, **forma** (`-102..100`) e stato **In-Form** (con anteprima in tempo reale del valore effettivo), e **aspetto** (colore della pelle e capelli)
- **Cercare, filtrare e ordinare** la tabella della rosa per nome, numero di maglia, ruolo, stato, nazionalità, stato In-Form o somma minima delle abilità

![Screenshot](screenshot.png)

**Sicurezza e flusso di lavoro**
- **Undo / Redo** (`Ctrl+Z` / `Ctrl+Y`) su ogni modifica
- **Anteprima delle modifiche e avvisi** prima del salvataggio
- **Backup automatici** accanto al file modificato (`NAME.bak` per il file originale + rotazione `NAME.prev1.bak`..`NAME.prev3.bak`)
- Supporto opzionale al drag-and-drop installando `tkinterdnd2` (`pip install tkinterdnd2`)
- **Comandi da terminale** (`info`, `check`, `set-balance`, `fit-all`, `clear-cards`, `selftest`)

L'applicazione è stata sviluppata inizialmente in vibe coding e poi rifinita manualmente. Al momento non è ancora disponibile una versione compilata: per eseguirla è necessario avere Python 3 installato sul proprio sistema operativo. I contributi per correggere, migliorare ed espandere il progetto sono i benvenuti!

#### Avvio

Per avviare l'editor grafico:
```bash
python SWOSForge_3.0.py
```
Oppure aprendo direttamente un file `.car`:
```bash
python SWOSForge_3.0.py percorso/al/SAVE.CAR
```

#### Installazione di Python

Per eseguire SWOS Forge è necessario avere **Python 3.8+** (con Tkinter) installato sul proprio sistema:

- **Windows**: scaricare il programma di installazione ufficiale da [python.org/downloads](https://www.python.org/downloads/) ed eseguirlo. **Importante:** durante l'installazione, selezionare la casella **"Add Python to PATH"**.
- **macOS**: scaricare il programma di installazione da [python.org/downloads](https://www.python.org/downloads/) ed eseguire il file `.pkg`, oppure usare Homebrew con `brew install python`.
- **Linux**: installare Python 3 e Tkinter tramite il gestore pacchetti della propria distribuzione (ad esempio `sudo apt install python3 python3-tk` su Ubuntu/Debian).

Al termine dell'installazione, verificare aprendo un terminale o il prompt dei comandi ed eseguendo `python --version` (Windows) o `python3 --version` (macOS/Linux).
