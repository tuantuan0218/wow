#!/bin/bash
# air_logicx_slim.sh — Logic Pro .logicx 工程瘦身脚本（在 Air / macOS 上跑）
#
# 背景：.logicx 是 macOS package 目录（Show Package Contents 可见），
#       里面除音频素材外还有大量可再生成的辅助数据（Undo 历史、Freeze 文件等），
#       删这些可以瘦身而完全不伤工程。
#
# 用法示例：
#   bash air_logicx_slim.sh                          # dry-run：扫描 ~/Music ~/Desktop ~/Downloads 下全部 .logicx，只出报告
#   bash air_logicx_slim.sh ~/Desktop/foo.logicx     # dry-run：只报告指定工程
#   bash air_logicx_slim.sh ~/Music                  # dry-run：扫描指定根目录
#   bash air_logicx_slim.sh --apply ~/Music          # --apply：真删【明确安全项】；删前写 manifest
#
# 退出码：0 正常；1 参数/环境错误；2 dry-run 发现有「需用户确认」档待处理
#
# 【明确安全项】--apply 会删的（均可由 Logic 再生成或为系统垃圾）：
#   1. Contents/Alternatives/*/…/Undo/            撤销历史（只丢 undo 记录，不丢工程数据）
#   2. Contents/Media/Freeze Files/*               冻结轨渲染缓存（关掉冻结/重新冻结即再生）
#   3. 包内所有 .DS_Store                          Finder 垃圾
#   4. 同目录下 *.logicx~ 备份副本                 Logic 崩溃备份，需 owner 看过 manifest 再定
#      —— 此项实际列为 CONFIRM 档，--apply 不自动删，只报告
# 【需用户确认】--apply 绝不碰：
#   * Contents/Media/Audio Files/ 里的 .wav/.aif/.caf —— 工程以文件名相对引用这些音频，
#     删任何一个都会在下次打开时弹「文件丢失」，轨道静音甚至数据错位 → 只报告、绝不删。
#   * Contents/Media/Bounces/* —— 可能是 owner 手动导出的成品，归 owner 判断。
#
# manifest：--apply 删除前先把清单（路径+字节大小）写到
#           ~/Documents/logicx_slim_manifest_<时间戳>.txt，删完追加结果行。

set -u

APPLY=0
TARGETS=()
for a in "$@"; do
  case "$a" in
    --apply) APPLY=1 ;;
    -h|--help) sed -n '2,40p' "$0"; exit 0 ;;
    -*) echo "未知参数: $a" >&2; exit 1 ;;
    *) TARGETS+=("$a") ;;
  esac
done
[ ${#TARGETS[@]} -eq 0 ] && TARGETS=("$HOME/Music" "$HOME/Desktop" "$HOME/Downloads")

TS=$(date +%Y%m%d-%H%M%S)
MANIFEST="$HOME/Documents/logicx_slim_manifest_${TS}.txt"
DRY_REPORT="${TMPDIR:-/tmp}/logicx_slim_dry_${TS}.txt"

kb2h() { # KB → 人类可读
  awk -v k="$1" 'BEGIN{
    if(k>=1048576) printf "%.2fG", k/1048576;
    else if(k>=1024) printf "%.1fM", k/1024;
    else printf "%dK", k}'
}

find_projects() {
  for root in "${TARGETS[@]}"; do
    [ -e "$root" ] || { echo "跳过（不存在）: $root" >&2; continue; }
    case "$root" in
      *.logicx)
        [ -d "$root" ] && echo "$root" || echo "跳过（不是目录）: $root" >&2 ;;
      *)
        [ -d "$root" ] && find "$root" -maxdepth 6 -type d -name '*.logicx' -prune -print 2>/dev/null \
          || echo "跳过（不存在）: $root" >&2 ;;
    esac
  done
}

# 对一个工程出报告；同时把「安全可删项」路径累积到全局 SAFE_LIST
report_project() {
  local p="$1"
  [ -d "$p" ] || return 0
  local total kb
  kb=$(du -sk "$p" 2>/dev/null | awk '{print $1}')
  total=$(kb2h "$kb")
  echo ""
  echo "==== 工程: $p  (总 ${total}) ===="

  # --- 各组成部分体积 ---
  local sub
  for sub in "Contents/Media/Audio Files" "Contents/Media/Bounces" "Contents/Media/Freeze Files" \
             "Contents/Alternatives" "Contents/Resources" "Contents/Media/pool"; do
    if [ -e "$p/$sub" ]; then
      local k2
      k2=$(du -sk "$p/$sub" 2>/dev/null | awk '{print $1}')
      printf "  %-32s %s\n" "$sub/" "$(kb2h "$k2")"
    fi
  done

  # --- Undo 目录（任何 Alternatives 之下）---
  local undo_dirs undo_kb=0 d
  undo_dirs=$(find "$p/Contents/Alternatives" -type d -name Undo 2>/dev/null)
  if [ -n "$undo_dirs" ]; then
    while IFS= read -r d; do
      local k3
      k3=$(du -sk "$d" 2>/dev/null | awk '{print $1}')
      undo_kb=$((undo_kb + k3))
      SAFE_LIST+=("$d")
      echo "  [SAFE 可删] $d  $(kb2h "$k3")"
    done <<< "$undo_dirs"
    echo "  （Undo 合计可释放: $(kb2h "$undo_kb")）"
  fi

  # --- Freeze Files ---
  local ff="$p/Contents/Media/Freeze Files"
  if [ -d "$ff" ]; then
    local fk
    fk=$(du -sk "$ff" 2>/dev/null | awk '{print $1}')
    SAFE_LIST+=("$ff")
    echo "  [SAFE 可删] $ff  $(kb2h "$fk")"
  fi

  # --- .DS_Store ---
  local ds
  ds=$(find "$p" -name '.DS_Store' -type f 2>/dev/null)
  if [ -n "$ds" ]; then
    local dsk=0
    while IFS= read -r ds_one; do
      local k4
      k4=$(du -sk "$ds_one" 2>/dev/null | awk '{print $1}')
      dsk=$((dsk + k4)); SAFE_LIST+=("$ds_one")
    done <<< "$ds"
    echo "  [SAFE 可删] .DS_Store x $(echo "$ds" | wc -l | tr -d ' ') 个  $(kb2h "$dsk")"
  fi

  # --- *.logicx~ 备份副本（CONFIRM 档）---
  local bak="${p}~"
  if [ -e "$bak" ]; then
    local bk
    bk=$(du -sk "$bak" 2>/dev/null | awk '{print $1}')
    CONFIRM_LIST+=("$bak")
    echo "  [CONFIRM 勿自动删] 备份副本 ${bak}  $(kb2h "$bk")"
  fi

  # --- Bounces（CONFIRM 档）---
  local bnc="$p/Contents/Media/Bounces"
  if [ -d "$bnc" ]; then
    local bck
    bck=$(du -sk "$bnc" 2>/dev/null | awk '{print $1}')
    [ "$bck" -gt 0 ] && echo "  [CONFIRM 勿自动删] ${bnc}/  $(kb2h "$bck")（可能是成品导出）"
  fi

  # --- 音频明细 top10（绝不删，只报告）---
  echo "  —— 音频文件 top10（工程引用，绝不自动删）——"
  find "$p/Contents/Media/Audio Files" -type f \( -iname '*.wav' -o -iname '*.aif' -o -iname '*.aiff' -o -iname '*.caf' \) -print0 2>/dev/null \
    | xargs -0 du -k 2>/dev/null | sort -rn | head -10 \
    | while read -r k f; do printf "    %8s  %s\n" "$(kb2h "$k")" "$(basename "$f")"; done

  # --- 疑似重复音频（>5MB 才哈希，控制耗时）---
  local dup_pairs
  dup_pairs=$(find "$p/Contents/Media/Audio Files" -type f -size +5M -print0 2>/dev/null \
    | xargs -0 -n 32 md5 -r 2>/dev/null)
  if [ -n "$dup_pairs" ]; then
    echo "$dup_pairs" | sort -k1,1 \
      | awk '{h=$1; sub(/^[^ ]+ /,""); if(h==ph){cnt[h]++; if(cnt[h]==1) print phnd[h]"\n"$0; else print $0}
              else {ph=h; cnt[h]=1; phnd[h]=$0}}' > "${TMPDIR:-/tmp}/_dup.$$"
    if [ -s "${TMPDIR:-/tmp}/_dup.$$" ]; then
      echo "  —— 疑似重复音频（同 md5，需 owner 确认后手动删，本脚本不动）——"
      sed 's/^/    /' "${TMPDIR:-/tmp}/_dup.$$"
    fi
    rm -f "${TMPDIR:-/tmp}/_dup.$$"
  fi
}

SAFE_LIST=()
CONFIRM_LIST=()
PROJECTS=$(find_projects)
[ -z "$PROJECTS" ] && { echo "未找到任何 .logicx 工程"; exit 1; }

if [ "$APPLY" -eq 0 ]; then
  while IFS= read -r p; do report_project "$p"; done <<< "$PROJECTS" > "$DRY_REPORT"
  cat "$DRY_REPORT"
  nsafe=${#SAFE_LIST[@]}
  echo ""
  echo "==================== DRY-RUN 总结 ===================="
  echo "  明确安全项共 $nsafe 个路径；确认档 ${#CONFIRM_LIST[@]} 个。"
  if [ "$nsafe" -gt 0 ]; then
    freed=$(du -ck "${SAFE_LIST[@]}" 2>/dev/null | tail -1 | awk '{print $1}')
    echo "  安全项合计可释放: $(kb2h "$freed")"
  else
    echo "  安全项合计可释放: 0K"
  fi
  echo "  完整报告: $DRY_REPORT"
  echo "  确认无误后执行:  bash $0 --apply <路径>"
  [ ${#CONFIRM_LIST[@]} -gt 0 ] && exit 2
  exit 0
fi

# ---------------- --apply ----------------
# 先收集（重复一遍 dry-run 的收集逻辑，保证 SAFE_LIST 完整）
while IFS= read -r p; do report_project "$p" > /dev/null; done <<< "$PROJECTS"

if [ ${#SAFE_LIST[@]} -eq 0 ]; then
  echo "没有可删的安全项，未做任何改动。"; exit 0
fi

mkdir -p "$HOME/Documents"
{
  echo "# logicx slim manifest  $(date '+%Y-%m-%d %H:%M:%S')"
  echo "# 目标: ${TARGETS[*]}"
  echo "# 格式: SIZE_KB<TAB>路径"
  for path in "${SAFE_LIST[@]}"; do
    printf '%s\t%s\n' "$(du -sk "$path" 2>/dev/null | awk '{print $1}')" "$path"
  done
} > "$MANIFEST"
echo "清单已写: $MANIFEST"

printf '%s\n' "${SAFE_LIST[@]}" | sort -u > "$MANIFEST.list"
fail=0
while IFS= read -r path; do
  case "$path" in
    */Contents/Media/Freeze\ Files|*/Undo)
      # 只清空内容、保留目录本身：Logic 需要时会重新写入
      ok=1
      for child in "$path"/* "$path"/.[!.]*; do
        [ -e "$child" ] || continue
        rm -rf "$child" 2>/dev/null || ok=0
      done
      [ "$ok" -eq 1 ] && echo "CLEARED	$path" >> "$MANIFEST" || { echo "FAILED	$path" >> "$MANIFEST"; fail=1; }
      ;;
    *)
      if rm -f "$path" 2>/dev/null && [ ! -e "$path" ]; then
        echo "DELETED	$path" >> "$MANIFEST"
      else
        echo "FAILED	$path" >> "$MANIFEST"
        fail=1
      fi
      ;;
  esac
done < "$MANIFEST.list"
rm -f "$MANIFEST.list"

# 注意：Freeze Files 与 Undo 目录本身保留（空目录），Logic 会在需要时重新写入。
echo "完成。结果见 manifest: $MANIFEST"
exit $fail
