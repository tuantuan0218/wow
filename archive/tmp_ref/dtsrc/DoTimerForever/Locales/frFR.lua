-- =========================================================================
-- DoTimer Forever - Locale: frFR
-- Only overrides keys defined in enUS.lua. Any missing key falls back
-- to English automatically. File must stay UTF-8 (without BOM).
-- =========================================================================

local _, ns = ...
local L = ns.NewLocale("frFR")

-- -------------------------------------------------------------------------
-- Chat / Slash commands
-- -------------------------------------------------------------------------
L.MSG_LOCKED         = "Ancre verrouillée et masquée."
L.MSG_UNLOCKED       = "Ancre déverrouillée et visible."
L.MSG_RESET          = "Position réinitialisée au centre de l'écran (déverrouillée)."
L.HELP_TITLE         = "Aide & commandes"
L.HELP_OPTIONS       = "Ouvrir le menu des options"
L.HELP_LOCK          = "Verrouiller/déverrouiller l'ancre (affiche ou masque le cadre)"
L.HELP_RESET         = "Replacer l'ancre au centre de l'écran"
L.HELP_LANG          = "Forcer la langue de l'addon (auto = langue du client)"
L.MSG_LANG_SET       = "Langue de l'addon : %s"
L.MSG_LANG_UNKNOWN   = "Langue inconnue « %s ». Disponibles : %s"
L.MSG_LANG_CURRENT   = "Langue actuelle de l'addon : %s (client : %s). Disponibles : %s"

-- -------------------------------------------------------------------------
-- Options: checkboxes (libellés courts : la pastille de couleur est à x=190)
-- -------------------------------------------------------------------------
L.OPT_LOCK           = "Verrouiller le cadre"
L.OPT_LOCK_TIP       = "Fige l'ancre à sa position et masque son arrière-plan."
L.OPT_NAMES          = "Noms des cibles"
L.OPT_NAMES_TIP      = "Affiche le nom et le niveau de la cible au-dessus de ses barres de suivi."
L.OPT_HEALTH         = "Barre de vie"
L.OPT_HEALTH_TIP     = "Affiche une barre de vie native, en temps réel, sous le nom de la cible."
L.OPT_DAMAGE         = "Barre de dégâts"
L.OPT_DAMAGE_TIP     = "Estime les dégâts périodiques restants des DoTs actifs. Quand cette barre dépasse la barre de vie, les DoTs suffiront à achever la cible."
L.OPT_TIMER          = "Temps restant"
L.OPT_TIMER_TIP      = "Affiche la durée restante en secondes à droite des barres de suivi."
L.OPT_TICKS          = "Ticks des sorts"
L.OPT_TICKS_TIP      = "Trace des repères à chaque tick périodique sur les barres actives."
L.OPT_ICONS          = "Icônes des sorts"
L.OPT_ICONS_TIP      = "Affiche l'icône du sort à gauche des barres de suivi."
L.OPT_DRAINS         = "Suivre les drains"
L.OPT_DRAINS_TIP     = "Suit les sorts canalisés : %s."
L.OPT_CURSES         = "Suivre les malédictions"
L.OPT_CURSES_TIP     = "Suit les malédictions : %s."
L.OPT_MARKERS        = "Icônes familier & focus"
L.OPT_MARKERS_TIP    = "Affiche le portrait de votre familier à côté de l'ennemi qu'il attaque, et une icône à côté de votre focus. Nécessite « Noms des cibles »."
L.OPT_MARKERS_FOCUS  = "Icône du focus"
L.OPT_MARKERS_FOCUS_TIP = "Affiche une icône à côté de votre focus. Nécessite « Noms des cibles »."
L.OPT_RAID_MARKS     = "Marqueurs de raid"
L.OPT_RAID_MARKS_TIP = "Affiche le marqueur de raid (crâne, croix…) à côté du nom de l'ennemi, pour distinguer les ennemis du même nom. Nécessite « Noms des cibles »."
L.OPT_DORMANT       = "Aucune édition de DoTimer n'est activée pour cette classe."
L.OPT_DORMANT_DISABLED = "%s est installée mais désactivée pour ce personnage : active-la dans la liste des AddOns, puis recharge (/reload)."
L.MSG_HIDDEN_TARGETS = "dans les instances, les ennemis sont cachés aux addons : DoTimer les suit grâce à leur plaque de nom. Affiche les plaques ennemies (touche V) pour suivre tes DoTs ici."
L.MSG_HIDDEN_OFF   = "dans les instances, les ennemis sont cachés aux addons : le suivi des DoTs est en pause ici. Tu peux essayer le mode donjon expérimental dans les options."
L.OPT_INSTANCE_MODE = "Mode donjon\n|cffff4040(expérimental)|r"
L.OPT_INSTANCE_MODE_TIP = "Dans les donjons et raids, le serveur cache les ennemis aux addons : DoTimer ne peut plus les distinguer. Ce mode les suit grâce à leur plaque de nom.\n\nGarde les plaques ennemies affichées (touche V). Si la plaque d'un ennemi disparaît (par exemple quand tu cibles un mob éloigné), son bloc est retiré et un nouveau DoT sur lui ouvre un nouveau bloc.\n\nExpérimental : tes retours sont les bienvenus !"
L.OPT_DISPLAY          = "Style d'affichage"
L.OPT_DISPLAY_BARS     = "Barres"
L.OPT_DISPLAY_ICONS    = "Icônes"
L.OPT_DISPLAY_TIP      = "Barres : une barre de temps par sort. Icônes : seulement l'icône du sort avec son temps restant dessous, le prochain sort à expirer en premier."
L.OPT_ICON_GROWTH      = "Sens des icônes"
L.OPT_ICON_GROWTH_H    = "Horizontal"
L.OPT_ICON_GROWTH_V    = "Vertical"
L.OPT_ICON_GROWTH_TIP  = "Horizontal : une ligne d'icônes par ennemi, les ennemis s'empilent selon le sens d'empilement. Vertical : une colonne d'icônes par ennemi."
L.OPT_COLUMN_GROWTH    = "Sens des colonnes"
L.OPT_COLUMN_RIGHT     = "Droite"
L.OPT_COLUMN_LEFT      = "Gauche"
L.OPT_COLUMN_GROWTH_TIP = "Icônes verticales : les nouveaux ennemis ajoutent une colonne à droite ou à gauche de l'ancre."
L.OPT_COLUMN_WIDTH     = "Largeur des colonnes"
L.OPT_COLUMN_WIDTH_TIP = "Icônes verticales : largeur de la colonne de chaque ennemi. Plus elle est large, plus le nom de l'ennemi est lisible."
L.OPT_ICON_SIZE        = "Taille des icônes"
L.OPT_ICON_SIZE_TIP    = "Taille des icônes du mode Icônes, en pixels."
L.OPT_ICON_SPACING     = "Espacement des icônes"
L.OPT_ICON_SPACING_TIP = "Écart entre les icônes du mode Icônes, en pixels."
L.OPT_ICON_BLINK       = "Clignotement (s)"
L.OPT_ICON_BLINK_TIP   = "Mode Icônes, alerte de fin : durée de chaque clignotement, d'opaque à estompé. Plus la valeur est haute, plus c'est lent."
L.OPT_ICON_SWIPE       = "Balayage de recharge"
L.OPT_ICON_SWIPE_TIP   = "Assombrit chaque icône dans le sens des aiguilles d'une montre à mesure que son temps s'écoule."
L.OPT_PREVIEW       = "Aperçu avec des cibles fictives"
L.OPT_PREVIEW_TIP   = "Affiche des cibles d'exemple avec les sorts de ta classe tant que cette fenêtre est ouverte, pour essayer tailles, couleurs et textures. Coupé en combat."
L.PREVIEW_NAME_1    = "Sentinelle corrompue des Profondeurs oubliées"
L.PREVIEW_NAME_2    = "Loup affamé"
L.PREVIEW_NAME_3    = "Mannequin d'entraînement"

-- Options tabs / Appearance & Layout (0.7.0)
L.TAB_GENERAL        = "Général"
L.TAB_LAYOUT         = "Disposition"
L.TAB_BARS           = "Barres"
L.TAB_ICONS          = "Icônes"
L.TAB_PROFILES       = "Profils"
L.PROF_CURRENT       = "Profil de ce personnage"
L.PROF_HELP          = "Chaque personnage a son propre profil, à son nom. Choisis le profil d'un autre personnage pour partager ses réglages (les changements s'appliquent alors aux deux), ou copie ses réglages ci-dessous pour partir de ceux-là."
L.PROF_NEW           = "Nouveau profil (à partir des réglages actuels)"
L.PROF_CREATE        = "Créer"
L.PROF_OTHER         = "Autre profil"
L.PROF_COPY          = "Copier ses réglages ici"
L.PROF_DELETE        = "Supprimer"
L.PROF_RESET         = "Réinitialiser ce profil"
L.PROF_CONFIRM       = "Confirmer ?"
L.PROF_PICK          = "choisis un profil"
L.PROF_USING         = "profil « %s » utilisé."
L.PROF_EXISTS        = "un profil nommé « %s » existe déjà."
L.PROF_COPIED        = "réglages copiés depuis « %s »."
L.PROF_DELETED       = "profil « %s » supprimé."
L.PROF_RESET_DONE    = "profil remis aux réglages par défaut."
L.MODE_INACTIVE_BARS = "Style Barres inactif : choisis le style dans l'onglet Disposition."
L.MODE_INACTIVE_ICONS = "Style Icônes inactif : choisis le style dans l'onglet Disposition."
L.OPT_BAR_HEIGHT     = "Hauteur des barres"
L.OPT_BAR_HEIGHT_TIP = "Hauteur des barres de timer, en pixels."
L.OPT_EXACT_TIP      = "Tapez une valeur exacte puis Entrée."
L.OPT_TEXTURE        = "Texture des barres"
L.OPT_TEXTURE_TIP    = "Texture des barres de timer. Les textures de LibSharedMedia sont aussi proposées si un autre addon la fournit."
L.OPT_GROWTH         = "Sens d'empilement"
L.OPT_GROWTH_DOWN    = "Vers le bas"
L.OPT_GROWTH_UP      = "Vers le haut"
L.OPT_GROWTH_TIP     = "Où s'ajoutent les nouveaux ennemis : sous l'ancre (vers le bas) ou au-dessus (vers le haut)."
L.TEX_SMOOTH         = "Lisse"
L.TEX_GLOSS          = "Brillant"
L.TEX_ROUND          = "Arrondi"
L.TEX_BEVEL          = "Biseau"
L.TEX_FLAT           = "Uni"
L.TEX_MINIMAL        = "Minimaliste"

-- -------------------------------------------------------------------------
-- Options: sliders
-- -------------------------------------------------------------------------
L.OPT_BAR_LENGTH     = "Largeur des blocs"
L.OPT_BAR_LENGTH_TIP = "Largeur du bloc de chaque ennemi : barres de suivi, et lignes du nom, de la vie et des dégâts au-dessus (aussi pour les icônes en ligne)."
L.OPT_SCALE          = "Échelle"
L.OPT_SCALE_TIP      = "Redimensionne proportionnellement l'ensemble du cadre de suivi."
L.OPT_TENTHS         = "Dixièmes de seconde"
L.OPT_TENTHS_ALWAYS  = "Toujours"
L.OPT_TENTHS_BELOW   = "Sous le seuil"
L.OPT_TENTHS_NEVER   = "Jamais"
L.OPT_TENTHS_TIP     = "Temps restant sous une minute : « 42.3s » avec les dixièmes, « 43s » sans. « Sous le seuil » affiche des secondes entières, puis les dixièmes pour les dernières secondes."
L.OPT_TENTHS_TIME    = "Seuil des dixièmes (s)"
L.OPT_TENTHS_TIME_TIP = "Avec « Sous le seuil » : les dixièmes de seconde s'affichent à partir de ce temps restant."

-- -------------------------------------------------------------------------
-- Options: colors
-- -------------------------------------------------------------------------
L.COLOR_PICKER       = "Sélecteur de couleur"
L.OPT_DOT_COLOR      = "Barres des DoTs"
L.COLOR_NAME_TIP     = "Cliquez pour changer la couleur du nom de la cible."
L.COLOR_HEALTH_TIP   = "Cliquez pour changer la couleur de la barre de vie."
L.COLOR_DAMAGE_TIP   = "Cliquez pour changer la couleur de la barre de dégâts prévus."
L.COLOR_TIMER_TIP    = "Cliquez pour changer la couleur du temps restant."
L.COLOR_TICKS_TIP    = "Cliquez pour changer la couleur des repères de tick."
L.COLOR_DOT_TIP      = "Cliquez pour changer la couleur principale des barres de DoT."

-- Expiry warning
L.OPT_WARN           = "Alerte de fin"
L.OPT_WARN_TIP       = "Change la couleur de la barre et la fait clignoter quand un DoT entame son dernier tick, ou pendant les dernières secondes d'une malédiction, pour savoir quand relancer. En mode Icônes, l'icône clignote et s'estompe à la place, à partir du seuil ci-dessous pour tous les sorts. Les drains canalisés ne sont pas concernés."
L.OPT_WARN_TIME      = "Seuil sans tick (s)"
L.OPT_WARN_TIME_TIP  = "Pour les malédictions (sans tick) : nombre de secondes avant la fin à partir duquel l'alerte se déclenche. Les DoTs alertent toujours à leur dernier tick (en mode Icônes, tous les sorts utilisent ce seuil)."
L.COLOR_WARN_TIP     = "Cliquez pour changer la couleur de l'alerte de fin."

-- -------------------------------------------------------------------------
-- Options: buttons (largeur 115 px)
-- -------------------------------------------------------------------------
L.BTN_RESET_POS      = "Réinit. position"
L.BTN_RESET_COLORS   = "Réinit. couleurs"
L.BTN_CLOSE          = "Fermer"

-- Game settings page (Esc > Options > AddOns)
L.SETTINGS_DESC      = "Suivi multi-cibles des DoTs, affaiblissements et canalisations sur WoW Forever, avec des éditions de classe (Démoniste, Prêtre Ombre). Tous les réglages se trouvent dans la fenêtre de DoTimer : couleurs, éléments affichés, taille des barres, alerte de fin et langue."
L.BTN_OPEN_OPTIONS   = "Ouvrir les options de DoTimer"
L.SETTINGS_COMMANDS  = "Commandes"

-- -------------------------------------------------------------------------
-- Language selector (LANGUAGE_NAME is shown in its own language in the list)
-- -------------------------------------------------------------------------
L.LANGUAGE_NAME      = "Français"
L.OPT_LANGUAGE       = "Langue"
L.OPT_LANGUAGE_TIP   = "Langue de l'interface de l'addon. Auto suit la langue du client."

-- -------------------------------------------------------------------------
-- Tooltip damage parser (see enUS.lua for the format). Verified on Wowhead Forever:
--   Corruption   : "lui inflige 40 points de dégâts d'Ombre en 12 sec."
--   Immolation   : "... puis 15 points supplémentaires de dégâts de feu en 15 sec."
--   Siphon de vie: "Transfère 11 points de vie ... toutes les 3 s. Dure 30 sec."
-- -------------------------------------------------------------------------
L.PARSE = {
    periodic = {
        { "(%d+)[^%d]-toutes les (%d+) s", 1, 2 },
    },
    duration = { "[Dd]ure (%d+) s", "pendant (%d+) s" },
    total = {
        { "(%d+)[^%d]-dégâts[^%d]-en (%d+) s", 1, 2 },
    },
}
