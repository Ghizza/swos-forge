# SWOS Forge

**🇬🇧 [English](#overview)** | **🇮🇹 [Italiano](#panoramica)**

---

### Overview

**SWOS Forge** is an application for editing `.CAR` career save files from **Sensible World of Soccer (SWOS)**.  
It's [available](https://github.com/Ghizza/swos-forge/releases) as a **Windows `.exe`**, a **Linux AppImage** and a **Python** script.

**Supported Sensible World of Soccer versions:**

1. SWOS United
2. SWOS 2020
3. SWOS 96/97

SWOS Forge automatically identifies the game version when opening a career save.

### Features

**Players**
- Editing of the seven **skills** (`PA`, `VE`, `HE`, `TA`, `CO`, `SP`, `FI`), each with a value from `0` to `7`.
- Editing of **nationality**, **role** (`G`, `RB`, `D`, `LB`, `RW`, `M`, `LW`, `A`), **value**, **form** (`-102..100`), **In-Form** status (with a live preview of the actual value), and **appearance** (skin tone and hair).
- **Health and injuries management**, including the option to heal the entire squad at once (**Set all fit**).
- **Disciplinary status management** (cards and suspensions per competition), with an option to clear all players' cards at once (**Clear all cards**).
- **Shirt number management**, including duplicate detection and a one-click **Fix duplicate #** action.
- **Squad search, filtering and sorting** by name, shirt number, position, status, nation, In-Form status, skills and other table columns.
- Player skill display with optional colour highlighting and rating stars.

**Club**
- **Home and Away kit editing**, with a live preview and a **Swap Home / Away** button.
- Support for all **50 colours** and **10 shirt patterns** in SWOS United.
- Support for the classic **10 colours** and **4 shirt styles** in SWOS 2020 and SWOS 96/97.
- **Bank balance management**, with the option to set a specific amount or choose from presets (up to €100,000,000).
- **Transfer totals reset** (buys, sales and season transfer slots).

![Screenshot](screenshot.png)

**Safety & workflow**
- **Undo / Redo** (`Ctrl+Z` / `Ctrl+Y`) for edits.
- **Change preview and warnings** before saving.
- **Automatic backups** beside the edited file: `NAME.bak` preserves the original file before the first change, while `NAME.prev1.bak` to `NAME.prev3.bak` keep the three most recent previous versions.
- **Recent files** and remembered working folders.
- Optional drag-and-drop support with `tkinterdnd2` (`pip install tkinterdnd2`).

Contributions to improve and expand the project are welcome!

### Credits & Acknowledgements

- Special thanks and credit go to **aerofan**, whose ongoing contributions play a key role in continuously expanding and improving the project.
- The app uses the beautiful [Flexoki](https://stephango.com/) colour scheme created by [Steph Ango](https://stephango.com/).

### Usage

**Note:** In the commands and filenames below, replace `X.X.X` with the actual version number of the file you downloaded. Make sure the filename matches the downloaded file exactly.

##### Executable (Windows)

Just double-click `SWOSForge-vX.X.X.exe`.

If Windows SmartScreen blocks the first launch, and you downloaded the file from the official project page, click **More info** and then **Run anyway**.

##### AppImage (Linux)

Make the file executable, then run it:

~~~bash
chmod +x SWOSForge-vX.X.X-x86_64.AppImage
./SWOSForge-vX.X.X-x86_64.AppImage
~~~

You can also enable **"Allow executing file as program"** (or similar) in the file's properties and double-click it.

If it does not start because FUSE is missing, run:

~~~bash
./SWOSForge-vX.X.X-x86_64.AppImage --appimage-extract-and-run
~~~

##### Python script

- **Windows:**

~~~bash
python SWOSForge-vX.X.X.py
~~~

- **macOS / Linux:**

~~~bash
python3 SWOSForge-vX.X.X.py
~~~

#### Requirements (Python version only)

- **Python 3.8 or newer**.
- **Tkinter** is required for the graphical interface.
- **tkinterdnd2** is optional and only required for drag-and-drop support.

No other third-party Python packages are required for normal use.

#### Installing Python and Tkinter (Python version only)

**Windows**
- Download Python from [python.org/downloads](https://www.python.org/downloads/) and run the installer.
- Make sure to select **"Add Python to PATH"** during installation.
- Tkinter is normally included with the standard Windows installer.

**macOS**
- Install Python 3 from [python.org/downloads](https://www.python.org/downloads/).
- You can also use Homebrew (`brew install python`). Make sure your Python installation includes Tkinter.

**Linux**
- Install Python 3 and Tkinter using your distribution's package manager.
- On Ubuntu/Debian, run:

~~~bash
sudo apt update
sudo apt install python3 python3-tk
~~~

Verify the installation:

~~~bash
python3 --version
~~~

On Windows, you can use:

~~~bash
python --version
~~~

To check that Tkinter is available on Linux, run:

~~~bash
python3 -m tkinter
~~~

A small test window should open. If it does not, install the Tkinter package provided by your Linux distribution.

* **Important for SWOS 2020:** keep the matching `.DB` file in the same folder as the `.CAR` save, with the same base filename. SWOS Forge uses this companion file to distinguish SWOS 2020 saves from SWOS 96/97 saves. If the `.DB` file is missing, a SWOS 2020 save may be identified as SWOS 96/97.

---

### Panoramica

**SWOS Forge** è un'applicazione per modificare i file di salvataggio delle carriere (`.CAR`) di **Sensible World of Soccer (SWOS)**.  
È [disponibile](https://github.com/Ghizza/swos-forge/releases) come **`.exe` per Windows**, **AppImage per Linux** e script **Python**.

**Versioni di Sensible World of Soccer supportate:**

1. SWOS United
2. SWOS 2020
3. SWOS 96/97

SWOS Forge identifica automaticamente la versione del gioco quando viene aperto un salvataggio di carriera.

### Funzionalità

**Giocatori**
- Modifica delle sette **abilità** (`PA`, `VE`, `HE`, `TA`, `CO`, `SP`, `FI`), ciascuna con valori da `0` a `7`.
- Modifica di **nazionalità**, **ruolo** (`G`, `RB`, `D`, `LB`, `RW`, `M`, `LW`, `A`), **valore**, **forma** (`-102..100`), stato **In-Form** (con anteprima in tempo reale del valore effettivo) e **aspetto** (carnagione e capelli).
- Gestione dello **stato di salute** (infortuni), con possibilità di rimettere in forma l'intera rosa in una sola volta (**Set all fit**).
- Gestione dello **stato disciplinare** (cartellini e squalifiche per competizione), con possibilità di azzerare i cartellini di tutti i giocatori in una sola volta (**Clear all cards**).
- Gestione dei **numeri di maglia**, con rilevamento dei duplicati e un'azione **Fix duplicate #** eseguibile con un solo clic.
- **Ricerca, filtri e ordinamento** della rosa per nome, numero di maglia, posizione, stato, nazionalità, stato In-Form, abilità e altre colonne della tabella.
- Visualizzazione delle abilità dei giocatori con evidenziazione opzionale a colori e stelle di valutazione.

**Squadra**
- Modifica delle **divise Home e Away**, con anteprima in tempo reale e un pulsante **Swap Home / Away** per scambiarle.
- Supporto a tutti i **50 colori** e ai **10 motivi delle maglie** in SWOS United.
- Supporto ai classici **10 colori** e ai **4 stili di maglia** in SWOS 2020 e SWOS 96/97.
- Gestione del **saldo bancario**, con possibilità di impostare un importo specifico oppure scegliere tra valori predefiniti (fino a €100.000.000).
- **Azzeramento dei totali dei trasferimenti** (acquisti, vendite e slot trasferimenti stagionali).

![Screenshot](screenshot.png)

**Sicurezza e gestione del lavoro**
- **Annullamento e ripristino** (`Ctrl+Z` / `Ctrl+Y`) delle modifiche.
- **Anteprima delle modifiche e avvisi** prima del salvataggio.
- **Backup automatici** accanto al file modificato: `NOME.bak` conserva il file originale prima della prima modifica, mentre da `NOME.prev1.bak` a `NOME.prev3.bak` vengono mantenute le tre versioni precedenti più recenti.
- **File recenti** e cartelle di lavoro memorizzate.
- Supporto opzionale al trascinamento dei file (drag-and-drop) tramite `tkinterdnd2` (`pip install tkinterdnd2`).

Sono graditi contributi per migliorare e ampliare il progetto!

### Crediti e ringraziamenti

- Un ringraziamento e un credito speciale vanno ad **aerofan**, il cui contributo costante è fondamentale per estendere e migliorare continuamente l'applicazione.
- L'app utilizza il bellissimo schema colori [Flexoki](https://stephango.com/) creato da [Steph Ango](https://stephango.com/).

### Utilizzo

**Nota:** Nei comandi e nei nomi dei file riportati di seguito, sostituisci `X.X.X` con il numero effettivo della versione del file scaricato. Assicurati che il nome corrisponda esattamente a quello del file scaricato.

##### Eseguibile (Windows)

Esegui `SWOSForge-vX.X.X.exe` con un doppio clic.

Se Windows SmartScreen blocca il primo avvio, dopo aver verificato di aver scaricato il file dalla pagina ufficiale del progetto, clicca su **Ulteriori informazioni** e poi su **Esegui comunque**.

##### AppImage (Linux)

Non è necessario installare Python o Tkinter. Rendi il file eseguibile e avvialo:

~~~bash
chmod +x SWOSForge-vX.X.X-x86_64.AppImage
./SWOSForge-vX.X.X-x86_64.AppImage
~~~

In alternativa, attiva **"Consenti l'esecuzione del file come programma"** (o voce simile) nelle proprietà del file e fai doppio clic.

Se non si avvia perché manca FUSE, esegui:

~~~bash
./SWOSForge-vX.X.X-x86_64.AppImage --appimage-extract-and-run
~~~

##### Script Python

- **Windows:**

~~~bash
python SWOSForge-vX.X.X.py
~~~

- **macOS / Linux:**

~~~bash
python3 SWOSForge-vX.X.X.py
~~~

#### Requisiti (solo versione Python)

- **Python 3.8 o versione successiva**.
- **Tkinter** è necessario per l'interfaccia grafica.
- **tkinterdnd2** è opzionale ed è necessario solo per il supporto al trascinamento dei file (drag-and-drop).

Per il normale utilizzo non sono richiesti altri pacchetti Python di terze parti.

#### Installazione di Python e Tkinter (solo versione Python)

**Windows**
- Scarica Python da [python.org/downloads](https://www.python.org/downloads/) ed esegui il programma di installazione.
- Durante l'installazione, assicurati di selezionare **"Add Python to PATH"**.
- Tkinter è normalmente incluso nel programma di installazione standard di Windows.

**macOS**
- Installa Python 3 da [python.org/downloads](https://www.python.org/downloads/).
- In alternativa, puoi utilizzare Homebrew (`brew install python`). Assicurati che la tua installazione di Python includa Tkinter.

**Linux**
- Installa Python 3 e Tkinter utilizzando il gestore pacchetti della tua distribuzione.
- Su Ubuntu/Debian, esegui:

~~~bash
sudo apt update
sudo apt install python3 python3-tk
~~~

Verifica l'installazione:

~~~bash
python3 --version
~~~

Su Windows puoi usare:

~~~bash
python --version
~~~

Per verificare che Tkinter sia disponibile su Linux, esegui:

~~~bash
python3 -m tkinter
~~~

Dovrebbe aprirsi una piccola finestra di test. In caso contrario, installa il pacchetto Tkinter fornito dalla tua distribuzione Linux.

* **Importante per SWOS 2020:** mantieni il file `.DB` corrispondente nella stessa cartella del salvataggio `.CAR`, con lo stesso nome di base. SWOS Forge utilizza questo file associato per distinguere i salvataggi di SWOS 2020 da quelli di SWOS 96/97. Se il file `.DB` è assente, un salvataggio di SWOS 2020 potrebbe essere identificato come SWOS 96/97.
