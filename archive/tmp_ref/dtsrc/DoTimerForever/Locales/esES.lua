-- =========================================================================
-- DoTimer Forever - Locale: esES / esMX
-- Only overrides keys defined in enUS.lua. Any missing key falls back
-- to English automatically. File must stay UTF-8 (without BOM).
-- =========================================================================

local _, ns = ...
local L = ns.NewLocale("esES", "esMX")

-- -------------------------------------------------------------------------
-- Chat / Slash commands
-- -------------------------------------------------------------------------
L.MSG_LOCKED         = "Ancla bloqueada y oculta."
L.MSG_UNLOCKED       = "Ancla desbloqueada y visible."
L.MSG_RESET          = "Posición restablecida al centro de la pantalla (desbloqueada)."
L.HELP_TITLE         = "Ayuda y comandos"
L.HELP_OPTIONS       = "Abrir el menú de opciones"
L.HELP_LOCK          = "Bloquear/desbloquear el ancla (muestra u oculta el marco)"
L.HELP_RESET         = "Devolver el ancla al centro de la pantalla"
L.HELP_LANG          = "Forzar el idioma del addon (auto = idioma del cliente)"
L.MSG_LANG_SET       = "Idioma del addon: %s"
L.MSG_LANG_UNKNOWN   = "Idioma desconocido «%s». Disponibles: %s"
L.MSG_LANG_CURRENT   = "Idioma actual del addon: %s (cliente: %s). Disponibles: %s"

-- -------------------------------------------------------------------------
-- Options: checkboxes (textos cortos: muestra de color en x=190)
-- -------------------------------------------------------------------------
L.OPT_LOCK           = "Bloquear marco"
L.OPT_LOCK_TIP       = "Fija el ancla en su posición y oculta su fondo."
L.OPT_NAMES          = "Nombre del objetivo"
L.OPT_NAMES_TIP      = "Muestra el nombre y el nivel del objetivo encima de sus barras de seguimiento."
L.OPT_HEALTH         = "Barra de salud"
L.OPT_HEALTH_TIP     = "Muestra una barra de salud nativa, en tiempo real, bajo el nombre del objetivo."
L.OPT_DAMAGE         = "Barra de daño"
L.OPT_DAMAGE_TIP     = "Estima el daño periódico restante de los DoTs activos. Si esta barra supera la barra de salud, los DoTs bastarán para rematar al objetivo."
L.OPT_TIMER          = "Tiempo restante"
L.OPT_TIMER_TIP      = "Muestra la duración restante en segundos a la derecha de las barras."
L.OPT_TICKS          = "Tics de hechizos"
L.OPT_TICKS_TIP      = "Dibuja una marca en cada tic periódico sobre las barras activas."
L.OPT_ICONS          = "Iconos de hechizos"
L.OPT_ICONS_TIP      = "Muestra el icono del hechizo a la izquierda de las barras."
L.OPT_DRAINS         = "Seguir drenajes"
L.OPT_DRAINS_TIP     = "Sigue los hechizos canalizados: %s."
L.OPT_CURSES         = "Seguir maldiciones"
L.OPT_CURSES_TIP     = "Sigue las maldiciones: %s."
L.OPT_MARKERS        = "Iconos de mascota y foco"
L.OPT_MARKERS_TIP    = "Muestra el retrato de tu mascota junto al enemigo que ataca y un icono junto a tu foco. Requiere «Nombre del objetivo»."
L.OPT_MARKERS_FOCUS  = "Icono de foco"
L.OPT_MARKERS_FOCUS_TIP = "Muestra un icono junto a tu foco. Requiere «Nombre del objetivo»."
L.OPT_RAID_MARKS     = "Marcas de banda"
L.OPT_RAID_MARKS_TIP = "Muestra la marca de banda (calavera, cruz…) junto al nombre del enemigo, para distinguir enemigos con el mismo nombre. Requiere «Nombre del objetivo»."
L.OPT_DORMANT       = "No hay ninguna edición de DoTimer activada para esta clase."
L.OPT_DORMANT_DISABLED = "%s está instalada pero desactivada para este personaje: actívala en la lista de AddOns y recarga (/reload)."
L.MSG_HIDDEN_TARGETS = "en las instancias los enemigos están ocultos para los addons: DoTimer los sigue mediante sus placas de nombre. Muestra las placas de enemigos (tecla V) para seguir tus DoTs aquí."
L.MSG_HIDDEN_OFF   = "en las instancias los enemigos están ocultos para los addons, así que el seguimiento de DoTs está en pausa aquí. Puedes probar el modo mazmorra experimental en las opciones."
L.OPT_INSTANCE_MODE = "Modo mazmorra\n|cffff4040(experimental)|r"
L.OPT_INSTANCE_MODE_TIP = "En mazmorras y bandas el servidor oculta los enemigos a los addons, así que DoTimer no puede distinguirlos. Este modo los sigue mediante sus placas de nombre.\n\nMantén visibles las placas de enemigos (tecla V). Si la placa de un enemigo desaparece (por ejemplo al seleccionar un enemigo lejano), su bloque se quita y un nuevo DoT sobre él abre un bloque nuevo.\n\nExperimental: ¡se agradecen comentarios!"
L.OPT_DISPLAY          = "Estilo de visualización"
L.OPT_DISPLAY_BARS     = "Barras"
L.OPT_DISPLAY_ICONS    = "Iconos"
L.OPT_DISPLAY_TIP      = "Barras: una barra de tiempo por hechizo. Iconos: solo el icono del hechizo con su tiempo restante debajo, el próximo en expirar primero."
L.OPT_ICON_GROWTH      = "Dirección de iconos"
L.OPT_ICON_GROWTH_H    = "Horizontal"
L.OPT_ICON_GROWTH_V    = "Vertical"
L.OPT_ICON_GROWTH_TIP  = "Horizontal: una fila de iconos por enemigo, los enemigos se apilan según la dirección de apilado. Vertical: una columna de iconos por enemigo."
L.OPT_COLUMN_GROWTH    = "Dirección de columnas"
L.OPT_COLUMN_RIGHT     = "Derecha"
L.OPT_COLUMN_LEFT      = "Izquierda"
L.OPT_COLUMN_GROWTH_TIP = "Iconos verticales: los nuevos enemigos añaden una columna a la derecha o a la izquierda del ancla."
L.OPT_COLUMN_WIDTH     = "Ancho de columna"
L.OPT_COLUMN_WIDTH_TIP = "Iconos verticales: ancho de la columna de cada enemigo. Cuanto más ancha, más se ve su nombre."
L.OPT_ICON_SIZE        = "Tamaño de iconos"
L.OPT_ICON_SIZE_TIP    = "Tamaño de los iconos de hechizo en modo Iconos, en píxeles."
L.OPT_ICON_SPACING     = "Espaciado de iconos"
L.OPT_ICON_SPACING_TIP = "Separación entre iconos en modo Iconos, en píxeles."
L.OPT_ICON_BLINK       = "Parpadeo (s)"
L.OPT_ICON_BLINK_TIP   = "Modo Iconos, aviso de fin: segundos de cada parpadeo, de opaco a difuminado. Más alto es más lento."
L.OPT_ICON_SWIPE       = "Barrido de reutilización"
L.OPT_ICON_SWIPE_TIP   = "Oscurece cada icono en sentido horario a medida que se agota su tiempo."
L.OPT_PREVIEW       = "Vista previa con objetivos de ejemplo"
L.OPT_PREVIEW_TIP   = "Muestra objetivos de ejemplo con los hechizos de tu clase mientras esta ventana está abierta, para probar tamaños, colores y texturas. Se desactiva en combate."
L.PREVIEW_NAME_1    = "Centinela corrupto de las Profundidades Olvidadas"
L.PREVIEW_NAME_2    = "Lobo hambriento"
L.PREVIEW_NAME_3    = "Muñeco de entrenamiento"

-- Options tabs / Appearance & Layout (0.7.0)
L.TAB_GENERAL        = "General"
L.TAB_LAYOUT         = "Diseño"
L.TAB_BARS           = "Barras"
L.TAB_ICONS          = "Iconos"
L.TAB_PROFILES       = "Perfiles"
L.PROF_CURRENT       = "Perfil de este personaje"
L.PROF_HELP          = "Cada personaje tiene su propio perfil, con su nombre. Elige el perfil de otro personaje para compartir sus ajustes (los cambios se aplican a ambos), o copia sus ajustes abajo para partir de ellos."
L.PROF_NEW           = "Nuevo perfil (a partir de los ajustes actuales)"
L.PROF_CREATE        = "Crear"
L.PROF_OTHER         = "Otro perfil"
L.PROF_COPY          = "Copiar sus ajustes aquí"
L.PROF_DELETE        = "Borrar"
L.PROF_RESET         = "Restablecer este perfil"
L.PROF_CONFIRM       = "¿Confirmar?"
L.PROF_PICK          = "elige un perfil"
L.PROF_USING         = "usando el perfil «%s»."
L.PROF_EXISTS        = "ya existe un perfil llamado «%s»."
L.PROF_COPIED        = "ajustes copiados de «%s»."
L.PROF_DELETED       = "perfil «%s» borrado."
L.PROF_RESET_DONE    = "perfil restablecido a los ajustes por defecto."
L.MODE_INACTIVE_BARS = "Estilo Barras no activo: elige el estilo en la pestaña Diseño."
L.MODE_INACTIVE_ICONS = "Estilo Iconos no activo: elige el estilo en la pestaña Diseño."
L.OPT_BAR_HEIGHT     = "Altura de barras"
L.OPT_BAR_HEIGHT_TIP = "Altura de las barras de temporizador, en píxeles."
L.OPT_EXACT_TIP      = "Escribe un valor exacto y pulsa Intro."
L.OPT_TEXTURE        = "Textura de barras"
L.OPT_TEXTURE_TIP    = "Textura de las barras de temporizador. También se muestran las texturas de LibSharedMedia si otro addon la proporciona."
L.OPT_GROWTH         = "Dirección de apilado"
L.OPT_GROWTH_DOWN    = "Hacia abajo"
L.OPT_GROWTH_UP      = "Hacia arriba"
L.OPT_GROWTH_TIP     = "Dónde se añaden los nuevos enemigos: debajo del ancla (hacia abajo) o encima (hacia arriba)."
L.TEX_SMOOTH         = "Suave"
L.TEX_GLOSS          = "Brillante"
L.TEX_ROUND          = "Redondeado"
L.TEX_BEVEL          = "Biselado"
L.TEX_FLAT           = "Plano"
L.TEX_MINIMAL        = "Minimalista"

-- -------------------------------------------------------------------------
-- Options: sliders
-- -------------------------------------------------------------------------
L.OPT_BAR_LENGTH     = "Ancho de bloque"
L.OPT_BAR_LENGTH_TIP = "Ancho del bloque de cada enemigo: barras de tiempo y las líneas de nombre, vida y daño encima (también para iconos en fila)."
L.OPT_SCALE          = "Escala"
L.OPT_SCALE_TIP      = "Escala proporcionalmente todo el marco de seguimiento."
L.OPT_TENTHS         = "Décimas de segundo"
L.OPT_TENTHS_ALWAYS  = "Siempre"
L.OPT_TENTHS_BELOW   = "Bajo el umbral"
L.OPT_TENTHS_NEVER   = "Nunca"
L.OPT_TENTHS_TIP     = "Tiempo restante inferior a un minuto: «42.3s» con décimas, «43s» sin ellas. «Bajo el umbral» muestra segundos enteros y luego décimas en los últimos segundos."
L.OPT_TENTHS_TIME    = "Umbral de décimas (s)"
L.OPT_TENTHS_TIME_TIP = "Con «Bajo el umbral»: las décimas de segundo se muestran a partir de este tiempo restante."

-- -------------------------------------------------------------------------
-- Options: colors
-- -------------------------------------------------------------------------
L.COLOR_PICKER       = "Selector de color"
L.OPT_DOT_COLOR      = "Barras de DoTs"
L.COLOR_NAME_TIP     = "Haz clic para cambiar el color del nombre del objetivo."
L.COLOR_HEALTH_TIP   = "Haz clic para cambiar el color de la barra de salud."
L.COLOR_DAMAGE_TIP   = "Haz clic para cambiar el color de la barra de daño previsto."
L.COLOR_TIMER_TIP    = "Haz clic para cambiar el color del tiempo restante."
L.COLOR_TICKS_TIP    = "Haz clic para cambiar el color de las marcas de tic."
L.COLOR_DOT_TIP      = "Haz clic para cambiar el color principal de las barras de DoT."

-- Expiry warning
L.OPT_WARN           = "Aviso de fin"
L.OPT_WARN_TIP       = "Cambia el color de la barra y la hace parpadear cuando un DoT entra en su último tic, o en los últimos segundos de una maldición, para saber cuándo relanzar. En modo Iconos, el icono parpadea y se difumina en su lugar, desde el umbral de abajo para todos los hechizos. Los drenajes canalizados no se ven afectados."
L.OPT_WARN_TIME      = "Umbral sin tics (s)"
L.OPT_WARN_TIME_TIP  = "Para maldiciones (sin tics): segundos antes del final a partir de los cuales empieza el aviso. Los DoTs siempre avisan en su último tic (en modo Iconos, todos los hechizos usan este umbral)."
L.COLOR_WARN_TIP     = "Haz clic para cambiar el color del aviso de fin."

-- -------------------------------------------------------------------------
-- Options: buttons (ancho 115 px)
-- -------------------------------------------------------------------------
L.BTN_RESET_POS      = "Restaurar pos."
L.BTN_RESET_COLORS   = "Restaurar colores"
L.BTN_CLOSE          = "Cerrar"

-- Game settings page (Esc > Options > AddOns)
L.SETTINGS_DESC      = "Seguimiento multiobjetivo de DoTs, perjuicios y canalizaciones en WoW Forever, con ediciones de clase (Brujo, Sacerdote de las Sombras). Todos los ajustes están en la ventana de DoTimer: colores, elementos mostrados, tamaño de las barras, aviso de fin e idioma."
L.BTN_OPEN_OPTIONS   = "Abrir opciones de DoTimer"
L.SETTINGS_COMMANDS  = "Comandos"

-- -------------------------------------------------------------------------
-- Language selector (LANGUAGE_NAME is shown in its own language in the list)
-- -------------------------------------------------------------------------
L.LANGUAGE_NAME      = "Español"
L.OPT_LANGUAGE       = "Idioma"
L.OPT_LANGUAGE_TIP   = "Idioma de la interfaz del addon. Auto sigue el idioma del cliente."

-- -------------------------------------------------------------------------
-- Tooltip damage parser (see enUS.lua for the format).
--   "Transfiere 15 p. de salud ... cada 3 s. Dura 30 s."
--   "le inflige 40 p. de daño de Sombras durante 12 s."
-- -------------------------------------------------------------------------
L.PARSE = {
    periodic = {
        { "(%d+)[^%d]-cada (%d+) s", 1, 2 },
    },
    duration = { "[Dd]ura (%d+) s", "durante (%d+) s" },
    total = {
        { "(%d+)[^%d]-durante (%d+) s", 1, 2 },
    },
}
