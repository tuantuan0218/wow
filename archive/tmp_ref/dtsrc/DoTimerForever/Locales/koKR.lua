-- =========================================================================
-- DoTimer Forever - Locale: koKR
-- Only overrides keys defined in enUS.lua. Any missing key falls back
-- to English automatically. File must stay UTF-8 (without BOM).
-- Blizzard's standard font objects fall back to Korean glyphs on every client
-- (checked on a French Forever client: Korean names render in chat and on
-- nameplates), so this locale is selectable everywhere. Set
-- L.REQUIRES_CJK_FONT = true to hide it again on non-CJK clients if needed.
-- =========================================================================

local _, ns = ...
local L = ns.NewLocale("koKR")

-- -------------------------------------------------------------------------
-- Chat / Slash commands
-- -------------------------------------------------------------------------
L.MSG_LOCKED         = "고정점이 잠기고 숨겨졌습니다."
L.MSG_UNLOCKED       = "고정점 잠금이 해제되어 표시됩니다."
L.MSG_RESET          = "위치를 화면 중앙으로 초기화했습니다 (잠금 해제)."
L.HELP_TITLE         = "도움말 및 명령어"
L.HELP_OPTIONS       = "설정 메뉴 열기"
L.HELP_LOCK          = "고정점 잠금/해제 (창 표시 또는 숨기기)"
L.HELP_RESET         = "고정점을 화면 중앙으로 되돌리기"
L.HELP_LANG          = "애드온 언어 설정 (auto = 게임 클라이언트 언어)"
L.MSG_LANG_SET       = "애드온 언어: %s"
L.MSG_LANG_UNKNOWN   = "알 수 없는 언어 \"%s\". 사용 가능: %s"
L.MSG_LANG_CURRENT   = "현재 애드온 언어: %s (클라이언트: %s). 사용 가능: %s"

-- -------------------------------------------------------------------------
-- Options: checkboxes
-- -------------------------------------------------------------------------
L.OPT_LOCK           = "창 잠금"
L.OPT_LOCK_TIP       = "고정점을 제자리에 고정하고 배경을 숨깁니다."
L.OPT_NAMES          = "대상 이름"
L.OPT_NAMES_TIP      = "타이머 바 위에 대상의 이름과 레벨을 표시합니다."
L.OPT_HEALTH         = "생명력 바"
L.OPT_HEALTH_TIP     = "대상의 생명력 바를 실시간으로 표시합니다."
L.OPT_DAMAGE         = "피해 바"
L.OPT_DAMAGE_TIP     = "활성 DoT의 남은 지속 피해를 예측합니다. 이 바가 생명력 바를 넘으면 DoT만으로 대상을 처치할 수 있습니다."
L.OPT_TIMER          = "남은 시간"
L.OPT_TIMER_TIP      = "타이머 바 오른쪽에 남은 시간을 표시합니다."
L.OPT_TICKS          = "주문 틱"
L.OPT_TICKS_TIP      = "활성 타이머 바에 주기적인 틱마다 구분선을 표시합니다."
L.OPT_ICONS          = "주문 아이콘"
L.OPT_ICONS_TIP      = "타이머 바 왼쪽에 주문 아이콘을 표시합니다."
L.OPT_DRAINS         = "흡수 주문 추적"
L.OPT_DRAINS_TIP     = "정신 집중 주문을 추적합니다: %s."
L.OPT_CURSES         = "저주 추적"
L.OPT_CURSES_TIP     = "저주를 추적합니다: %s."
L.OPT_MARKERS        = "소환수 및 주시 대상 아이콘"
L.OPT_MARKERS_TIP    = "소환수가 공격 중인 적 옆에 소환수 초상화를, 주시 대상 옆에 아이콘을 표시합니다. \"대상 이름\"이 필요합니다."
L.OPT_MARKERS_FOCUS  = "주시 대상 아이콘"
L.OPT_MARKERS_FOCUS_TIP = "주시 대상 옆에 아이콘을 표시합니다. \"대상 이름\"이 필요합니다."
L.OPT_RAID_MARKS     = "공격대 대상 표시"
L.OPT_RAID_MARKS_TIP = "적 이름 옆에 공격대 대상 표시(해골, 가위표 등)를 표시하여 이름이 같은 적을 구분합니다. \"대상 이름\"이 필요합니다."
L.OPT_DORMANT       = "이 직업에 사용 가능한 DoTimer 에디션이 없습니다."
L.OPT_DORMANT_DISABLED = "%s이(가) 설치되어 있지만 이 캐릭터에서 비활성화되어 있습니다. 애드온 목록에서 활성화한 뒤 다시 불러오세요 (/reload)."
L.MSG_HIDDEN_TARGETS = "인스턴스에서는 적 정보가 애드온에 숨겨지므로 DoTimer는 이름표로 적을 추적합니다. 여기서 DoT를 추적하려면 적 이름표를 켜세요 (V 키)."
L.MSG_HIDDEN_OFF   = "인스턴스에서는 적 정보가 애드온에 숨겨지므로 여기서는 DoT 추적이 일시 중지됩니다. 옵션에서 실험적 던전 모드를 사용해 볼 수 있습니다."
L.OPT_INSTANCE_MODE = "던전 모드\n|cffff4040(실험적)|r"
L.OPT_INSTANCE_MODE_TIP = "던전과 공격대에서는 서버가 적 정보를 애드온에 숨기므로 DoTimer가 적을 구별할 수 없습니다. 이 모드는 대신 이름표로 적을 추적합니다.\n\n적 이름표를 켜 두세요 (V 키). 적의 이름표가 사라지면 (예: 멀리 있는 적을 대상으로 지정할 때) 해당 블록이 제거되고, 그 적에게 새 DoT를 걸면 새 블록이 열립니다.\n\n실험적 기능입니다. 의견을 환영합니다!"
L.OPT_DISPLAY          = "표시 방식"
L.OPT_DISPLAY_BARS     = "바"
L.OPT_DISPLAY_ICONS    = "아이콘"
L.OPT_DISPLAY_TIP      = "바: 주문마다 시간 바 하나. 아이콘: 주문 아이콘과 그 아래 남은 시간만 표시하며, 가장 먼저 끝나는 주문이 앞에 옵니다."
L.OPT_ICON_GROWTH      = "아이콘 방향"
L.OPT_ICON_GROWTH_H    = "가로"
L.OPT_ICON_GROWTH_V    = "세로"
L.OPT_ICON_GROWTH_TIP  = "가로: 적마다 아이콘 한 줄, 적은 쌓기 방향에 따라 쌓입니다. 세로: 적마다 아이콘 한 열."
L.OPT_COLUMN_GROWTH    = "열 방향"
L.OPT_COLUMN_RIGHT     = "오른쪽"
L.OPT_COLUMN_LEFT      = "왼쪽"
L.OPT_COLUMN_GROWTH_TIP = "세로 아이콘: 새 적이 기준점의 오른쪽 또는 왼쪽에 열을 추가합니다."
L.OPT_COLUMN_WIDTH     = "열 너비"
L.OPT_COLUMN_WIDTH_TIP = "세로 아이콘: 각 적 열의 너비. 넓을수록 적 이름이 더 많이 보입니다."
L.OPT_ICON_SIZE        = "아이콘 크기"
L.OPT_ICON_SIZE_TIP    = "아이콘 모드의 주문 아이콘 크기 (픽셀)."
L.OPT_ICON_SPACING     = "아이콘 간격"
L.OPT_ICON_SPACING_TIP = "아이콘 모드의 아이콘 사이 간격 (픽셀)."
L.OPT_ICON_BLINK       = "깜박임 간격 (초)"
L.OPT_ICON_BLINK_TIP   = "아이콘 모드, 만료 경고: 불투명에서 흐려지기까지 한 번 깜박이는 시간(초). 높을수록 느립니다."
L.OPT_ICON_SWIPE       = "재사용 대기 효과"
L.OPT_ICON_SWIPE_TIP   = "시간이 줄어들수록 각 아이콘을 시계 방향으로 어둡게 합니다."
L.OPT_PREVIEW       = "예시 대상으로 미리 보기"
L.OPT_PREVIEW_TIP   = "이 창이 열려 있는 동안 직업 주문이 걸린 예시 대상을 표시하여 크기, 색상, 텍스처를 시험할 수 있습니다. 전투 중에는 꺼집니다."
L.PREVIEW_NAME_1    = "잊힌 심연의 타락한 파수병"
L.PREVIEW_NAME_2    = "굶주린 늑대"
L.PREVIEW_NAME_3    = "훈련용 허수아비"

-- Options tabs / Appearance & Layout (0.7.0)
L.TAB_GENERAL        = "일반"
L.TAB_LAYOUT         = "배치"
L.TAB_BARS           = "바"
L.TAB_ICONS          = "아이콘"
L.TAB_PROFILES       = "프로필"
L.PROF_CURRENT       = "이 캐릭터의 프로필"
L.PROF_HELP          = "캐릭터마다 이름으로 된 자체 프로필이 있습니다. 다른 캐릭터의 프로필을 선택하면 설정을 공유하고(변경 사항이 둘 다에 적용됨), 아래에서 그 설정을 복사해 시작할 수도 있습니다."
L.PROF_NEW           = "새 프로필 (현재 설정에서)"
L.PROF_CREATE        = "만들기"
L.PROF_OTHER         = "다른 프로필"
L.PROF_COPY          = "이 설정을 여기로 복사"
L.PROF_DELETE        = "삭제"
L.PROF_RESET         = "이 프로필 초기화"
L.PROF_CONFIRM       = "확인?"
L.PROF_PICK          = "프로필 선택"
L.PROF_USING         = "“%s” 프로필을 사용합니다."
L.PROF_EXISTS        = "“%s” 프로필이 이미 있습니다."
L.PROF_COPIED        = "“%s”에서 설정을 복사했습니다."
L.PROF_DELETED       = "“%s” 프로필을 삭제했습니다."
L.PROF_RESET_DONE    = "프로필을 기본 설정으로 초기화했습니다."
L.MODE_INACTIVE_BARS = "바 방식이 꺼져 있습니다. 배치 탭에서 방식을 선택하세요."
L.MODE_INACTIVE_ICONS = "아이콘 방식이 꺼져 있습니다. 배치 탭에서 방식을 선택하세요."
L.OPT_BAR_HEIGHT     = "바 높이"
L.OPT_BAR_HEIGHT_TIP = "타이머 바의 높이(픽셀)입니다."
L.OPT_EXACT_TIP      = "정확한 값을 입력하고 Enter를 누르세요."
L.OPT_TEXTURE        = "바 텍스처"
L.OPT_TEXTURE_TIP    = "타이머 바의 텍스처입니다. 다른 애드온이 LibSharedMedia를 제공하면 해당 텍스처도 표시됩니다."
L.OPT_GROWTH         = "쌓는 방향"
L.OPT_GROWTH_DOWN    = "아래로"
L.OPT_GROWTH_UP      = "위로"
L.OPT_GROWTH_TIP     = "새 적이 추가되는 위치: 고정점 아래(아래로) 또는 위(위로)."
L.TEX_SMOOTH         = "부드러움"
L.TEX_GLOSS          = "광택"
L.TEX_ROUND          = "둥근"
L.TEX_BEVEL          = "경사"
L.TEX_FLAT           = "평면"
L.TEX_MINIMAL        = "미니멀"

-- -------------------------------------------------------------------------
-- Options: sliders
-- -------------------------------------------------------------------------
L.OPT_BAR_LENGTH     = "블록 너비"
L.OPT_BAR_LENGTH_TIP = "각 적 블록의 너비: 시간 바와 그 위의 이름, 생명력, 피해 줄 (한 줄 아이콘에도 적용)."
L.OPT_SCALE          = "크기"
L.OPT_SCALE_TIP      = "추적 창 전체의 크기를 비율에 맞게 조절합니다."
L.OPT_TENTHS         = "0.1초 단위"
L.OPT_TENTHS_ALWAYS  = "항상"
L.OPT_TENTHS_BELOW   = "기준 미만"
L.OPT_TENTHS_NEVER   = "표시 안 함"
L.OPT_TENTHS_TIP     = "1분 미만 남은 시간: 0.1초 단위로 \"42.3s\", 정수 초로 \"43s\". \"기준 미만\"은 정수 초로 표시하다가 마지막 몇 초는 0.1초 단위로 표시합니다."
L.OPT_TENTHS_TIME    = "0.1초 표시 기준 (초)"
L.OPT_TENTHS_TIME_TIP = "\"기준 미만\" 선택 시: 남은 시간이 이 값 이하가 되면 0.1초 단위로 표시합니다."

-- -------------------------------------------------------------------------
-- Options: colors
-- -------------------------------------------------------------------------
L.COLOR_PICKER       = "색상 선택"
L.OPT_DOT_COLOR      = "DoT 바"
L.COLOR_NAME_TIP     = "클릭하여 대상 이름 색상을 변경합니다."
L.COLOR_HEALTH_TIP   = "클릭하여 생명력 바 색상을 변경합니다."
L.COLOR_DAMAGE_TIP   = "클릭하여 예상 피해 바 색상을 변경합니다."
L.COLOR_TIMER_TIP    = "클릭하여 남은 시간 색상을 변경합니다."
L.COLOR_TICKS_TIP    = "클릭하여 틱 구분선 색상을 변경합니다."
L.COLOR_DOT_TIP      = "클릭하여 DoT 바의 기본 색상을 변경합니다."

-- Expiry warning
L.OPT_WARN           = "종료 경고"
L.OPT_WARN_TIP       = "DoT가 마지막 틱에 들어가거나 저주의 마지막 몇 초 동안 바 색상을 바꾸고 깜박여 다시 걸 때를 알려 줍니다. 아이콘 모드에서는 대신 아이콘이 깜박이며 흐려지고, 모든 주문에 아래 기준이 적용됩니다. 정신 집중 흡수 주문은 해당되지 않습니다."
L.OPT_WARN_TIME      = "틱 없는 주문 기준 (초)"
L.OPT_WARN_TIME_TIP  = "저주(틱 없음): 만료 몇 초 전에 경고를 시작할지 정합니다. DoT는 항상 마지막 틱에 경고합니다 (아이콘 모드에서는 모든 주문이 이 기준을 사용)."
L.COLOR_WARN_TIP     = "클릭하여 종료 경고 색상을 변경합니다."

-- -------------------------------------------------------------------------
-- Options: buttons
-- -------------------------------------------------------------------------
L.BTN_RESET_POS      = "위치 초기화"
L.BTN_RESET_COLORS   = "색상 초기화"
L.BTN_CLOSE          = "닫기"

-- Game settings page (Esc > Options > AddOns)
L.SETTINGS_DESC      = "WoW Forever를 위한 다중 대상 DoT, 약화 효과, 정신 집중 주문 추적기이며 직업별 에디션(흑마법사, 암흑 사제)을 제공합니다. 모든 설정은 DoTimer 창에 있습니다: 색상, 표시 요소, 바 크기, 종료 경고, 언어."
L.BTN_OPEN_OPTIONS   = "DoTimer 설정 열기"
L.SETTINGS_COMMANDS  = "명령어"

-- -------------------------------------------------------------------------
-- Language selector (LANGUAGE_NAME is shown in its own language in the list)
-- -------------------------------------------------------------------------
L.LANGUAGE_NAME      = "한국어"
L.OPT_LANGUAGE       = "언어"
L.OPT_LANGUAGE_TIP   = "애드온 인터페이스 언어입니다. Auto는 게임 클라이언트 언어를 따릅니다."

-- -------------------------------------------------------------------------
-- Tooltip damage parser (see enUS.lua for the format). Verified on Wowhead Forever:
--   부패        : "대상을 부패시켜 12초에 걸쳐 총 40의 암흑 피해를 입힙니다."
--   제물        : "... 화염 피해를 입히고 추가로 15초에 걸쳐 총 15의 화염 피해를 입힙니다."
--   생명력 착취 : "대상으로부터 3초마다 11의 생명력을 흡수합니다. 30초 동안 지속됩니다."
--   생명력 흡수 : "대상으로부터 1초마다 10의 생명력을 흡수합니다. 5초 동안 지속됩니다."
-- Duration comes before the amount. No character classes with Hangul (multi-byte).
-- -------------------------------------------------------------------------
L.PARSE = {
    periodic = {
        { "(%d+)초마다 (%d+)", 2, 1 },
    },
    duration = { "(%d+)초 동안 지속" },
    total = {
        { "(%d+)초에 걸쳐 총 (%d+)", 2, 1 },
        { "(%d+)초에 걸쳐 (%d+)의", 2, 1 },                        -- 정신의 채찍 (no 총)
    },
}
