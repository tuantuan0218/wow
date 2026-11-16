-- =========================================================================
-- DoTimer Forever - Locale: deDE
-- Only overrides keys defined in enUS.lua. Any missing key falls back
-- to English automatically. File must stay UTF-8 (without BOM).
-- =========================================================================

local _, ns = ...
local L = ns.NewLocale("deDE")

-- -------------------------------------------------------------------------
-- Chat / Slash commands
-- -------------------------------------------------------------------------
L.MSG_LOCKED         = "Anker gesperrt und ausgeblendet."
L.MSG_UNLOCKED       = "Anker entsperrt und sichtbar."
L.MSG_RESET          = "Position auf die Bildschirmmitte zurückgesetzt (entsperrt)."
L.HELP_TITLE         = "Hilfe & Befehle"
L.HELP_OPTIONS       = "Optionsmenü öffnen"
L.HELP_LOCK          = "Anker sperren/entsperren (Rahmen ein-/ausblenden)"
L.HELP_RESET         = "Ankerposition auf die Bildschirmmitte zurücksetzen"
L.HELP_LANG          = "Sprache des Addons erzwingen (auto = Sprache des Spielclients)"
L.MSG_LANG_SET       = "Addon-Sprache: %s"
L.MSG_LANG_UNKNOWN   = "Unbekannte Sprache „%s“. Verfügbar: %s"
L.MSG_LANG_CURRENT   = "Aktuelle Addon-Sprache: %s (Client: %s). Verfügbar: %s"

-- -------------------------------------------------------------------------
-- Options: checkboxes (kurze Texte: Farbfeld bei x=190)
-- -------------------------------------------------------------------------
L.OPT_LOCK           = "Rahmen sperren"
L.OPT_LOCK_TIP       = "Fixiert den Ankerrahmen an seiner Position und blendet seinen Hintergrund aus."
L.OPT_NAMES          = "Zielnamen"
L.OPT_NAMES_TIP      = "Zeigt Name und Stufe des Ziels über seinen aktiven Timerleisten an."
L.OPT_HEALTH         = "Gesundheitsleiste"
L.OPT_HEALTH_TIP     = "Zeigt unter dem Zielnamen eine native Gesundheitsleiste in Echtzeit an."
L.OPT_DAMAGE         = "Schadensleiste"
L.OPT_DAMAGE_TIP     = "Schätzt den verbleibenden periodischen Schaden aktiver DoTs. Übersteigt diese Leiste die Gesundheitsleiste, reichen die DoTs aus, um das Ziel zu töten."
L.OPT_TIMER          = "Restzeit"
L.OPT_TIMER_TIP      = "Zeigt die verbleibende Dauer in Sekunden rechts auf den Timerleisten an."
L.OPT_TICKS          = "Zauberticks"
L.OPT_TICKS_TIP      = "Zeichnet für jeden periodischen Tick eine Markierung auf die aktiven Leisten."
L.OPT_ICONS          = "Zaubersymbole"
L.OPT_ICONS_TIP      = "Zeigt das Zaubersymbol links neben den Timerleisten an."
L.OPT_DRAINS         = "Entzüge verfolgen"
L.OPT_DRAINS_TIP     = "Verfolgt kanalisierte Zauber: %s."
L.OPT_CURSES         = "Flüche verfolgen"
L.OPT_CURSES_TIP     = "Verfolgt Flüche: %s."
L.OPT_MARKERS        = "Begleiter- & Fokussymbole"
L.OPT_MARKERS_TIP    = "Zeigt das Porträt Eures Begleiters neben dem Gegner, den er angreift, und ein Symbol neben Eurem Fokusziel. Erfordert „Zielnamen“."
L.OPT_MARKERS_FOCUS  = "Fokussymbol"
L.OPT_MARKERS_FOCUS_TIP = "Zeigt ein Symbol neben Eurem Fokusziel. Erfordert „Zielnamen“."
L.OPT_RAID_MARKS     = "Zielmarkierungen"
L.OPT_RAID_MARKS_TIP = "Zeigt die Zielmarkierung (Totenkopf, Kreuz …) neben dem Namen des Gegners, um gleichnamige Gegner zu unterscheiden. Erfordert „Zielnamen“."
L.OPT_DORMANT       = "Für diese Klasse ist keine DoTimer-Edition aktiviert."
L.OPT_DORMANT_DISABLED = "%s ist installiert, aber für diesen Charakter deaktiviert: In der AddOn-Liste aktivieren und neu laden (/reload)."
L.MSG_HIDDEN_TARGETS = "in Instanzen sind Gegner für Addons verborgen: DoTimer verfolgt sie über ihre Namensplaketten. Blende gegnerische Namensplaketten ein (Taste V), um deine DoTs hier zu verfolgen."
L.MSG_HIDDEN_OFF   = "in Instanzen sind Gegner für Addons verborgen, daher ist die DoT-Verfolgung hier pausiert. Du kannst den experimentellen Dungeon-Modus in den Optionen ausprobieren."
L.OPT_INSTANCE_MODE = "Dungeon-Modus\n|cffff4040(experimentell)|r"
L.OPT_INSTANCE_MODE_TIP = "In Dungeons und Schlachtzügen verbirgt der Server Gegner vor Addons, sodass DoTimer sie nicht unterscheiden kann. Dieser Modus verfolgt sie stattdessen über ihre Namensplaketten.\n\nLass gegnerische Namensplaketten eingeblendet (Taste V). Verschwindet die Plakette eines Gegners (z. B. wenn du einen weit entfernten Gegner anvisierst), wird sein Block entfernt und ein neuer DoT darauf öffnet einen neuen Block.\n\nExperimentell: Rückmeldungen willkommen!"
L.OPT_DISPLAY          = "Anzeigestil"
L.OPT_DISPLAY_BARS     = "Balken"
L.OPT_DISPLAY_ICONS    = "Symbole"
L.OPT_DISPLAY_TIP      = "Balken: ein Zeitbalken pro Zauber. Symbole: nur das Zaubersymbol mit der Restzeit darunter, der als Nächstes ablaufende Zauber zuerst."
L.OPT_ICON_GROWTH      = "Symbolrichtung"
L.OPT_ICON_GROWTH_H    = "Horizontal"
L.OPT_ICON_GROWTH_V    = "Vertikal"
L.OPT_ICON_GROWTH_TIP  = "Horizontal: eine Symbolreihe pro Gegner, Gegner werden nach der Stapelrichtung gestapelt. Vertikal: eine Symbolspalte pro Gegner."
L.OPT_COLUMN_GROWTH    = "Spaltenrichtung"
L.OPT_COLUMN_RIGHT     = "Rechts"
L.OPT_COLUMN_LEFT      = "Links"
L.OPT_COLUMN_GROWTH_TIP = "Vertikale Symbole: neue Gegner fügen rechts oder links vom Anker eine Spalte hinzu."
L.OPT_COLUMN_WIDTH     = "Spaltenbreite"
L.OPT_COLUMN_WIDTH_TIP = "Vertikale Symbole: Breite der Spalte jedes Gegners. Breitere Spalten zeigen mehr vom Namen."
L.OPT_ICON_SIZE        = "Symbolgröße"
L.OPT_ICON_SIZE_TIP    = "Größe der Zaubersymbole im Symbolmodus, in Pixeln."
L.OPT_ICON_SPACING     = "Symbolabstand"
L.OPT_ICON_SPACING_TIP = "Abstand zwischen den Symbolen im Symbolmodus, in Pixeln."
L.OPT_ICON_BLINK       = "Blinkintervall (s)"
L.OPT_ICON_BLINK_TIP   = "Symbolmodus, Ablaufwarnung: Sekunden pro Blinken, von deckend bis verblasst. Höher ist langsamer."
L.OPT_ICON_SWIPE       = "Abklingzeit-Wischeffekt"
L.OPT_ICON_SWIPE_TIP   = "Verdunkelt jedes Symbol im Uhrzeigersinn, während seine Zeit abläuft."
L.OPT_PREVIEW       = "Vorschau mit Beispielzielen"
L.OPT_PREVIEW_TIP   = "Zeigt Beispielziele mit den Zaubern deiner Klasse, solange dieses Fenster offen ist, um Größen, Farben und Texturen zu testen. Im Kampf deaktiviert."
L.PREVIEW_NAME_1    = "Verderbter Wächter der vergessenen Tiefen"
L.PREVIEW_NAME_2    = "Hungriger Wolf"
L.PREVIEW_NAME_3    = "Trainingsattrappe"

-- Options tabs / Appearance & Layout (0.7.0)
L.TAB_GENERAL        = "Allgemein"
L.TAB_LAYOUT         = "Anordnung"
L.TAB_BARS           = "Balken"
L.TAB_ICONS          = "Symbole"
L.TAB_PROFILES       = "Profile"
L.PROF_CURRENT       = "Profil dieses Charakters"
L.PROF_HELP          = "Jeder Charakter hat ein eigenes Profil mit seinem Namen. Wähle das Profil eines anderen Charakters, um seine Einstellungen zu teilen (Änderungen gelten dann für beide), oder kopiere unten seine Einstellungen als Ausgangspunkt."
L.PROF_NEW           = "Neues Profil (aus den aktuellen Einstellungen)"
L.PROF_CREATE        = "Erstellen"
L.PROF_OTHER         = "Anderes Profil"
L.PROF_COPY          = "Einstellungen hierher kopieren"
L.PROF_DELETE        = "Löschen"
L.PROF_RESET         = "Dieses Profil zurücksetzen"
L.PROF_CONFIRM       = "Bestätigen?"
L.PROF_PICK          = "Profil wählen"
L.PROF_USING         = "Profil „%s“ wird verwendet."
L.PROF_EXISTS        = "Ein Profil namens „%s“ existiert bereits."
L.PROF_COPIED        = "Einstellungen aus „%s“ kopiert."
L.PROF_DELETED       = "Profil „%s“ gelöscht."
L.PROF_RESET_DONE    = "Profil auf Standardeinstellungen zurückgesetzt."
L.MODE_INACTIVE_BARS = "Stil Balken nicht aktiv: Stil im Reiter Anordnung wählen."
L.MODE_INACTIVE_ICONS = "Stil Symbole nicht aktiv: Stil im Reiter Anordnung wählen."
L.OPT_BAR_HEIGHT     = "Leistenhöhe"
L.OPT_BAR_HEIGHT_TIP = "Höhe der Timerleisten in Pixeln."
L.OPT_EXACT_TIP      = "Genauen Wert eingeben und Eingabe drücken."
L.OPT_TEXTURE        = "Leistentextur"
L.OPT_TEXTURE_TIP    = "Textur der Timerleisten. Texturen aus LibSharedMedia werden ebenfalls angeboten, wenn ein anderes Addon sie bereitstellt."
L.OPT_GROWTH         = "Stapelrichtung"
L.OPT_GROWTH_DOWN    = "Nach unten"
L.OPT_GROWTH_UP      = "Nach oben"
L.OPT_GROWTH_TIP     = "Wo neue Gegner hinzugefügt werden: unter dem Anker (nach unten) oder darüber (nach oben)."
L.TEX_SMOOTH         = "Glatt"
L.TEX_GLOSS          = "Glanz"
L.TEX_ROUND          = "Rund"
L.TEX_BEVEL          = "Abgeschrägt"
L.TEX_FLAT           = "Flach"
L.TEX_MINIMAL        = "Minimal"

-- -------------------------------------------------------------------------
-- Options: sliders
-- -------------------------------------------------------------------------
L.OPT_BAR_LENGTH     = "Blockbreite"
L.OPT_BAR_LENGTH_TIP = "Breite des Blocks jedes Gegners: Zeitbalken sowie Namens-, Lebens- und Schadenszeilen darüber (auch für Symbole in einer Reihe)."
L.OPT_SCALE          = "Skalierung"
L.OPT_SCALE_TIP      = "Skaliert den gesamten Tracker-Rahmen proportional."
L.OPT_TENTHS         = "Zehntelsekunden"
L.OPT_TENTHS_ALWAYS  = "Immer"
L.OPT_TENTHS_BELOW   = "Unter Schwelle"
L.OPT_TENTHS_NEVER   = "Nie"
L.OPT_TENTHS_TIP     = "Restzeit unter einer Minute: „42.3s“ mit Zehnteln, „43s“ ohne. „Unter Schwelle“ zeigt ganze Sekunden, in den letzten Sekunden dann Zehntel."
L.OPT_TENTHS_TIME    = "Zehntel-Schwelle (s)"
L.OPT_TENTHS_TIME_TIP = "Bei „Unter Schwelle“: Zehntelsekunden werden ab dieser Restzeit angezeigt."

-- -------------------------------------------------------------------------
-- Options: colors
-- -------------------------------------------------------------------------
L.COLOR_PICKER       = "Farbwähler"
L.OPT_DOT_COLOR      = "DoT-Timerleisten"
L.COLOR_NAME_TIP     = "Klicken, um die Farbe des Zielnamens zu ändern."
L.COLOR_HEALTH_TIP   = "Klicken, um die Farbe der Gesundheitsleiste zu ändern."
L.COLOR_DAMAGE_TIP   = "Klicken, um die Farbe der Schadensprognose zu ändern."
L.COLOR_TIMER_TIP    = "Klicken, um die Farbe der Restzeit zu ändern."
L.COLOR_TICKS_TIP    = "Klicken, um die Farbe der Tickmarkierungen zu ändern."
L.COLOR_DOT_TIP      = "Klicken, um die Hauptfarbe der DoT-Leisten zu ändern."

-- Expiry warning
L.OPT_WARN           = "Ablaufwarnung"
L.OPT_WARN_TIP       = "Ändert die Balkenfarbe und lässt ihn pulsieren, wenn ein DoT seinen letzten Tick erreicht oder in den letzten Sekunden eines Fluchs, damit du weißt, wann du neu wirken musst. Im Symbolmodus blinkt das Symbol stattdessen und verblasst, ab der Schwelle unten für jeden Zauber. Kanalisierte Entzüge sind nicht betroffen."
L.OPT_WARN_TIME      = "Schwelle ohne Ticks (Sek.)"
L.OPT_WARN_TIME_TIP  = "Für Flüche (ohne Ticks): Sekunden vor Ablauf, ab denen die Warnung beginnt. DoTs warnen immer bei ihrem letzten Tick (im Symbolmodus nutzen alle Zauber diese Schwelle)."
L.COLOR_WARN_TIP     = "Klicken, um die Farbe der Ablaufwarnung zu ändern."

-- -------------------------------------------------------------------------
-- Options: buttons (Breite 115 px)
-- -------------------------------------------------------------------------
L.BTN_RESET_POS      = "Standardposition"
L.BTN_RESET_COLORS   = "Standardfarben"
L.BTN_CLOSE          = "Schließen"

-- Game settings page (Esc > Options > AddOns)
L.SETTINGS_DESC      = "Multi-Ziel-Tracker für DoTs, Schwächungszauber und Kanalisierungen auf WoW Forever, mit Klasseneditionen (Hexenmeister, Schattenpriester). Alle Einstellungen befinden sich im DoTimer-Fenster: Farben, angezeigte Elemente, Leistengröße, Ablaufwarnung und Sprache."
L.BTN_OPEN_OPTIONS   = "DoTimer-Optionen öffnen"
L.SETTINGS_COMMANDS  = "Befehle"

-- -------------------------------------------------------------------------
-- Language selector (LANGUAGE_NAME is shown in its own language in the list)
-- -------------------------------------------------------------------------
L.LANGUAGE_NAME      = "Deutsch"
L.OPT_LANGUAGE       = "Sprache"
L.OPT_LANGUAGE_TIP   = "Sprache der Addon-Oberfläche. Auto folgt der Sprache des Spielclients."

-- -------------------------------------------------------------------------
-- Tooltip damage parser (see enUS.lua for the format).
-- German often puts the duration BEFORE the amount (verified on Wowhead Forever):
--   Corruption : "verursacht 12 Sek. lang 40 Punkt(e) Schattenschaden."
--   Immolate   : "... sowie im Verlauf von 15 Sek. insgesamt 15 zusätzlichen Feuerschaden zu."
--   Siphon Life: "Überträgt alle 3 Sek. 11 Gesundheit ... Hält 30 Sek. lang an."
--   Drain Life : "Überträgt alle 1 Sek. 10 Gesundheit ... Hält 5 Sek. lang an."
-- -------------------------------------------------------------------------
L.PARSE = {
    periodic = {
        { "(%d+)[^%d]-alle (%d+) Sek", 1, 2 },      -- "36 Schattenschaden alle 1 Sek."
        { "alle (%d+) Sek%.?%s*(%d+)", 2, 1 },      -- "alle 3 Sek. 11 Gesundheit"
    },
    duration = { "[Hh]ält (%d+) Sek", "[Ff]ür (%d+) Sek", "(%d+) Sek%.? lang" },
    total = {
        { "(%d+) Sek%.? lang (%d+)", 2, 1 },                  -- "12 Sek. lang 40 Punkt(e)"
        { "(%d+)[^%d]-über (%d+) Sek", 1, 2 },                -- "40 Schattenschaden über 12 Sek."
        { "[Vv]erlauf von (%d+) Sek%.?[^%d]-(%d+)", 2, 1 },   -- "im Verlauf von 15 Sek. insgesamt 15"
        { "(%d+)[^%d]-[Vv]erlauf von (%d+) Sek", 1, 2 },      -- "20 Feuerschaden im Verlauf von 15 Sek."
    },
}
