-- =========================================================================
-- DoTimer Forever - Locale: itIT
-- Only overrides keys defined in enUS.lua. Any missing key falls back
-- to English automatically. File must stay UTF-8 (without BOM).
-- =========================================================================

local _, ns = ...
local L = ns.NewLocale("itIT")

-- -------------------------------------------------------------------------
-- Chat / Slash commands
-- -------------------------------------------------------------------------
L.MSG_LOCKED         = "Ancora bloccata e nascosta."
L.MSG_UNLOCKED       = "Ancora sbloccata e visibile."
L.MSG_RESET          = "Posizione ripristinata al centro dello schermo (sbloccata)."
L.HELP_TITLE         = "Aiuto e comandi"
L.HELP_OPTIONS       = "Apri il menu delle opzioni"
L.HELP_LOCK          = "Blocca/sblocca l'ancora (mostra o nasconde il riquadro)"
L.HELP_RESET         = "Riporta l'ancora al centro dello schermo"
L.HELP_LANG          = "Forza la lingua dell'addon (auto = lingua del client)"
L.MSG_LANG_SET       = "Lingua dell'addon: %s"
L.MSG_LANG_UNKNOWN   = "Lingua sconosciuta «%s». Disponibili: %s"
L.MSG_LANG_CURRENT   = "Lingua attuale dell'addon: %s (client: %s). Disponibili: %s"

-- -------------------------------------------------------------------------
-- Options: checkboxes (testi brevi: campione di colore a x=190)
-- -------------------------------------------------------------------------
L.OPT_LOCK           = "Blocca riquadro"
L.OPT_LOCK_TIP       = "Fissa l'ancora nella sua posizione e ne nasconde lo sfondo."
L.OPT_NAMES          = "Nomi dei bersagli"
L.OPT_NAMES_TIP      = "Mostra nome e livello del bersaglio sopra le sue barre dei timer."
L.OPT_HEALTH         = "Barra della salute"
L.OPT_HEALTH_TIP     = "Mostra una barra della salute nativa, in tempo reale, sotto il nome del bersaglio."
L.OPT_DAMAGE         = "Barra dei danni"
L.OPT_DAMAGE_TIP     = "Stima i danni periodici rimanenti dei DoT attivi. Se questa barra supera la barra della salute, i DoT basteranno a finire il bersaglio."
L.OPT_TIMER          = "Tempo rimanente"
L.OPT_TIMER_TIP      = "Mostra la durata rimanente in secondi a destra delle barre dei timer."
L.OPT_TICKS          = "Tick incantesimi"
L.OPT_TICKS_TIP      = "Disegna un segno a ogni tick periodico sulle barre attive."
L.OPT_ICONS          = "Icone incantesimi"
L.OPT_ICONS_TIP      = "Mostra l'icona dell'incantesimo a sinistra delle barre dei timer."
L.OPT_DRAINS         = "Traccia risucchi"
L.OPT_DRAINS_TIP     = "Traccia gli incantesimi canalizzati: %s."
L.OPT_CURSES         = "Traccia maledizioni"
L.OPT_CURSES_TIP     = "Traccia le maledizioni: %s."
L.OPT_MARKERS        = "Icone famiglio e focus"
L.OPT_MARKERS_TIP    = "Mostra il ritratto del famiglio accanto al nemico che attacca e un'icona accanto al tuo focus. Richiede «Nomi dei bersagli»."
L.OPT_MARKERS_FOCUS  = "Icona del focus"
L.OPT_MARKERS_FOCUS_TIP = "Mostra un'icona accanto al tuo focus. Richiede «Nomi dei bersagli»."
L.OPT_RAID_MARKS     = "Simboli di incursione"
L.OPT_RAID_MARKS_TIP = "Mostra il simbolo di incursione (teschio, croce…) accanto al nome del nemico, per distinguere nemici con lo stesso nome. Richiede «Nomi dei bersagli»."
L.OPT_DORMANT       = "Nessuna edizione di DoTimer è attiva per questa classe."
L.OPT_DORMANT_DISABLED = "%s è installata ma disattivata per questo personaggio: attivala nell'elenco degli AddOn, poi ricarica (/reload)."
L.MSG_HIDDEN_TARGETS = "nelle istanze i nemici sono nascosti agli addon: DoTimer li segue tramite le loro barre del nome. Mostra le barre dei nemici (tasto V) per seguire i tuoi DoT qui."
L.MSG_HIDDEN_OFF   = "nelle istanze i nemici sono nascosti agli addon, quindi il monitoraggio dei DoT è in pausa qui. Puoi provare la modalità spedizione sperimentale nelle opzioni."
L.OPT_INSTANCE_MODE = "Modalità spedizione\n|cffff4040(sperimentale)|r"
L.OPT_INSTANCE_MODE_TIP = "Nelle spedizioni e nelle incursioni il server nasconde i nemici agli addon, quindi DoTimer non può distinguerli. Questa modalità li segue tramite le loro barre del nome.\n\nTieni visibili le barre dei nemici (tasto V). Se la barra di un nemico scompare (ad esempio quando selezioni un nemico lontano), il suo blocco viene rimosso e un nuovo DoT su di lui apre un nuovo blocco.\n\nSperimentale: i tuoi commenti sono benvenuti!"
L.OPT_DISPLAY          = "Stile di visualizzazione"
L.OPT_DISPLAY_BARS     = "Barre"
L.OPT_DISPLAY_ICONS    = "Icone"
L.OPT_DISPLAY_TIP      = "Barre: una barra del tempo per incantesimo. Icone: solo l'icona dell'incantesimo con il tempo rimanente sotto, il prossimo a scadere per primo."
L.OPT_ICON_GROWTH      = "Direzione icone"
L.OPT_ICON_GROWTH_H    = "Orizzontale"
L.OPT_ICON_GROWTH_V    = "Verticale"
L.OPT_ICON_GROWTH_TIP  = "Orizzontale: una riga di icone per nemico, i nemici si impilano secondo la direzione di impilamento. Verticale: una colonna di icone per nemico."
L.OPT_COLUMN_GROWTH    = "Direzione colonne"
L.OPT_COLUMN_RIGHT     = "Destra"
L.OPT_COLUMN_LEFT      = "Sinistra"
L.OPT_COLUMN_GROWTH_TIP = "Icone verticali: i nuovi nemici aggiungono una colonna a destra o a sinistra dell'ancora."
L.OPT_COLUMN_WIDTH     = "Larghezza colonne"
L.OPT_COLUMN_WIDTH_TIP = "Icone verticali: larghezza della colonna di ogni nemico. Più è larga, più si legge il nome."
L.OPT_ICON_SIZE        = "Dimensione icone"
L.OPT_ICON_SIZE_TIP    = "Dimensione delle icone in modalità Icone, in pixel."
L.OPT_ICON_SPACING     = "Spaziatura icone"
L.OPT_ICON_SPACING_TIP = "Spazio tra le icone in modalità Icone, in pixel."
L.OPT_ICON_BLINK       = "Lampeggio (s)"
L.OPT_ICON_BLINK_TIP   = "Modalità Icone, avviso di scadenza: secondi per ogni lampeggio, da opaco a sbiadito. Più alto è più lento."
L.OPT_ICON_SWIPE       = "Effetto ricarica"
L.OPT_ICON_SWIPE_TIP   = "Scurisce ogni icona in senso orario man mano che il suo tempo scorre."
L.OPT_PREVIEW       = "Anteprima con bersagli di esempio"
L.OPT_PREVIEW_TIP   = "Mostra bersagli di esempio con gli incantesimi della tua classe finché questa finestra è aperta, per provare dimensioni, colori e texture. Disattivata in combattimento."
L.PREVIEW_NAME_1    = "Sentinella corrotta delle Profondità Dimenticate"
L.PREVIEW_NAME_2    = "Lupo affamato"
L.PREVIEW_NAME_3    = "Manichino da addestramento"

-- Options tabs / Appearance & Layout (0.7.0)
L.TAB_GENERAL        = "Generale"
L.TAB_LAYOUT         = "Disposizione"
L.TAB_BARS           = "Barre"
L.TAB_ICONS          = "Icone"
L.TAB_PROFILES       = "Profili"
L.PROF_CURRENT       = "Profilo di questo personaggio"
L.PROF_HELP          = "Ogni personaggio ha il suo profilo, con il suo nome. Scegli il profilo di un altro personaggio per condividerne le impostazioni (le modifiche valgono per entrambi), o copia qui sotto le sue impostazioni per partire da quelle."
L.PROF_NEW           = "Nuovo profilo (dalle impostazioni attuali)"
L.PROF_CREATE        = "Crea"
L.PROF_OTHER         = "Altro profilo"
L.PROF_COPY          = "Copia qui le sue impostazioni"
L.PROF_DELETE        = "Elimina"
L.PROF_RESET         = "Ripristina questo profilo"
L.PROF_CONFIRM       = "Confermi?"
L.PROF_PICK          = "scegli un profilo"
L.PROF_USING         = "profilo «%s» in uso."
L.PROF_EXISTS        = "esiste già un profilo chiamato «%s»."
L.PROF_COPIED        = "impostazioni copiate da «%s»."
L.PROF_DELETED       = "profilo «%s» eliminato."
L.PROF_RESET_DONE    = "profilo riportato alle impostazioni predefinite."
L.MODE_INACTIVE_BARS = "Stile Barre non attivo: scegli lo stile nella scheda Disposizione."
L.MODE_INACTIVE_ICONS = "Stile Icone non attivo: scegli lo stile nella scheda Disposizione."
L.OPT_BAR_HEIGHT     = "Altezza barre"
L.OPT_BAR_HEIGHT_TIP = "Altezza delle barre dei timer, in pixel."
L.OPT_EXACT_TIP      = "Digita un valore esatto e premi Invio."
L.OPT_TEXTURE        = "Texture delle barre"
L.OPT_TEXTURE_TIP    = "Texture delle barre dei timer. Vengono proposte anche le texture di LibSharedMedia se un altro addon la fornisce."
L.OPT_GROWTH         = "Direzione di impilamento"
L.OPT_GROWTH_DOWN    = "Verso il basso"
L.OPT_GROWTH_UP      = "Verso l'alto"
L.OPT_GROWTH_TIP     = "Dove vengono aggiunti i nuovi nemici: sotto l'ancora (verso il basso) o sopra (verso l'alto)."
L.TEX_SMOOTH         = "Liscio"
L.TEX_GLOSS          = "Lucido"
L.TEX_ROUND          = "Arrotondato"
L.TEX_BEVEL          = "Smussato"
L.TEX_FLAT           = "Piatto"
L.TEX_MINIMAL        = "Minimale"

-- -------------------------------------------------------------------------
-- Options: sliders
-- -------------------------------------------------------------------------
L.OPT_BAR_LENGTH     = "Larghezza blocchi"
L.OPT_BAR_LENGTH_TIP = "Larghezza del blocco di ogni nemico: barre del tempo e righe di nome, vita e danni sopra (anche per le icone in riga)."
L.OPT_SCALE          = "Scala"
L.OPT_SCALE_TIP      = "Ridimensiona proporzionalmente l'intero riquadro di tracciamento."
L.OPT_TENTHS         = "Decimi di secondo"
L.OPT_TENTHS_ALWAYS  = "Sempre"
L.OPT_TENTHS_BELOW   = "Sotto la soglia"
L.OPT_TENTHS_NEVER   = "Mai"
L.OPT_TENTHS_TIP     = "Tempo rimanente sotto il minuto: «42.3s» con i decimi, «43s» senza. «Sotto la soglia» mostra secondi interi, poi i decimi negli ultimi secondi."
L.OPT_TENTHS_TIME    = "Soglia dei decimi (s)"
L.OPT_TENTHS_TIME_TIP = "Con «Sotto la soglia»: i decimi di secondo compaiono a partire da questo tempo rimanente."

-- -------------------------------------------------------------------------
-- Options: colors
-- -------------------------------------------------------------------------
L.COLOR_PICKER       = "Selettore colore"
L.OPT_DOT_COLOR      = "Barre dei DoT"
L.COLOR_NAME_TIP     = "Clicca per cambiare il colore del nome del bersaglio."
L.COLOR_HEALTH_TIP   = "Clicca per cambiare il colore della barra della salute."
L.COLOR_DAMAGE_TIP   = "Clicca per cambiare il colore della barra dei danni previsti."
L.COLOR_TIMER_TIP    = "Clicca per cambiare il colore del tempo rimanente."
L.COLOR_TICKS_TIP    = "Clicca per cambiare il colore dei segni di tick."
L.COLOR_DOT_TIP      = "Clicca per cambiare il colore principale delle barre dei DoT."

-- Expiry warning
L.OPT_WARN           = "Avviso fine"
L.OPT_WARN_TIP       = "Cambia il colore della barra e la fa pulsare quando un DoT entra nel suo ultimo tick, o negli ultimi secondi di una maledizione, per sapere quando rilanciare. In modalità Icone l'icona lampeggia e sbiadisce invece, dalla soglia qui sotto per ogni incantesimo. I risucchi canalizzati non sono interessati."
L.OPT_WARN_TIME      = "Soglia senza tick (s)"
L.OPT_WARN_TIME_TIP  = "Per le maledizioni (senza tick): secondi prima della scadenza da cui parte l'avviso. I DoT avvisano sempre al loro ultimo tick (in modalità Icone tutti gli incantesimi usano questa soglia)."
L.COLOR_WARN_TIP     = "Clicca per cambiare il colore dell'avviso di scadenza."

-- -------------------------------------------------------------------------
-- Options: buttons (larghezza 115 px)
-- -------------------------------------------------------------------------
L.BTN_RESET_POS      = "Ripristina pos."
L.BTN_RESET_COLORS   = "Ripristina colori"
L.BTN_CLOSE          = "Chiudi"

-- Game settings page (Esc > Options > AddOns)
L.SETTINGS_DESC      = "Tracciamento multi-bersaglio di DoT, penalità e canalizzazioni su WoW Forever, con edizioni per classe (Stregone, Sacerdote Ombra). Tutte le impostazioni si trovano nella finestra di DoTimer: colori, elementi mostrati, dimensione delle barre, avviso di scadenza e lingua."
L.BTN_OPEN_OPTIONS   = "Apri le opzioni di DoTimer"
L.SETTINGS_COMMANDS  = "Comandi"

-- -------------------------------------------------------------------------
-- Language selector (LANGUAGE_NAME is shown in its own language in the list)
-- -------------------------------------------------------------------------
L.LANGUAGE_NAME      = "Italiano"
L.OPT_LANGUAGE       = "Lingua"
L.OPT_LANGUAGE_TIP   = "Lingua dell'interfaccia dell'addon. Auto segue la lingua del client."

-- -------------------------------------------------------------------------
-- Tooltip damage parser (see enUS.lua for the format).
-- Verified on Wowhead Forever (Beta: many itIT descriptions are still English,
-- those are handled by ns.PARSE_EN):
--   Corruzione: "Corrompe il bersaglio infliggendo 40 danni da ombra in 12 s."
-- Standard WoW itIT phrasing for periodic effects:
--   "Trasferisce 10 punti salute ogni 1 s ... Dura 5 s."
-- -------------------------------------------------------------------------
L.PARSE = {
    periodic = {
        { "(%d+)[^%d]-ogni (%d+) s", 1, 2 },
    },
    duration = { "[Dd]ura (%d+) s", "per (%d+) s" },
    total = {
        { "(%d+)[^%d]-danni[^%d]-in (%d+) s", 1, 2 },
    },
}
