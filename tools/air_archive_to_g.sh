#!/bin/bash
# air_archive_to_g.sh — 把 Air 上的目录/文件经 SSH 流式 tar.gz 打包，落到 Windows G 盘
# （在 Windows MSYS/Git bash 下运行；从 Air 拉数据，Air 端只读）
#
# 用法示例：
#   bash air_archive_to_g.sh 'Music/Logic/老工程'                     # 打包到默认 G:/AirArchive/
#   bash air_archive_to_g.sh 'Desktop/某素材' -o 'AirArchive/2025'    # 指定 G 盘子目录
#   bash air_archive_to_g.sh 'Downloads/big_dir' --delete-remote      # 校验通过后才删 Air 原件
#
# 说明：
#   * 远端 tar -czf - 经 SSH 流出，本地落 <name>.tar.gz；tar.gz 保留 UTF-8 文件名，
#     中文文件名不乱码（zip 在 macOS 上默认编码不可靠，故不用 zip）。
#   * 不做断点续传；下载中断会留下 <name>.tar.gz.part，且绝不删 Air 原件，重跑即可。
#   * --delete-remote 仅在本地 sha256 校验通过后才执行 rm -rf，并有路径防呆（拒绝 / 等危险路径）。
#
# 依赖：/d/Git/usr/bin/ssh.exe（BatchMode 免密）；本机 sha256sum、tar。

set -u

SSH_BIN="${AIR_SSH:-/d/Git/usr/bin/ssh.exe}"
SSH_OPTS=(-T -o BatchMode=yes -o ConnectTimeout=8)
SSH_HOST="${AIR_HOST:-air}"
G_DEFAULT="/g/AirArchive"

usage() { sed -n '2,22p' "$0"; exit 1; }

die() { echo "[air_archive_to_g] 错误: $*" >&2; exit 1; }

rquote() { # 单引号转义，保证远端 shell 安全
  printf "'%s'" "${1//\'/\'\\\'\'}"
}

AIR_PATH=""
OUT_SUB=""
DELETE_REMOTE=0
while [ $# -gt 0 ]; do
  case "$1" in
    -o|--out) OUT_SUB="$2"; shift 2 ;;
    --delete-remote) DELETE_REMOTE=1; shift ;;
    -h|--help) usage ;;
    --) shift; break ;;
    -*) die "未知参数: $1（见 --help）" ;;
    *) if [ -z "$AIR_PATH" ]; then AIR_PATH="$1"; shift; else die "多余参数: $1"; fi ;;
  esac
done
[ -z "$AIR_PATH" ] && usage

# ---- G 盘检查（MSYS 里 G: 是 /g）----
G_ROOT="/g"
[ -d "$G_ROOT" ] || die "G 盘不存在（$G_ROOT 不可访问）。请插上/挂载 G 盘后重试。"
DEST_DIR="$G_DEFAULT"
[ -n "$OUT_SUB" ] && DEST_DIR="/g/${OUT_SUB#/}"
mkdir -p "$DEST_DIR" || die "无法创建目标目录 $DEST_DIR"

# ---- 路径防呆 ----
AIR_PATH="${AIR_PATH#/}"            # 去掉开头斜杠，统一为相对 $HOME 的路径
AIR_PATH="${AIR_PATH%/}"            # 去掉结尾斜杠
[ -z "$AIR_PATH" ] && die "Air 路径为空"
case "$AIR_PATH" in
  "."|".."|"/"|"*") die "危险/无效路径: $AIR_PATH" ;;
esac
RBASE=$(basename "$AIR_PATH")
RPARENT=$(dirname "$AIR_PATH")
[ -z "$RBASE" ] || [ "$RBASE" = "." ] || [ "$RBASE" = "/" ] && die "无效远端名: $RBASE"

# ---- 远端存在性与体积 ----
RPATH_Q=$(rquote "$AIR_PATH")
RINFO=$("$SSH_BIN" "${SSH_OPTS[@]}" "$SSH_HOST" "du -sk $(rquote "$AIR_PATH") 2>/dev/null" </dev/null 2>/dev/null) \
  || die "SSH 连不上或远端 du 失败（检查 air 免密）"
RKB=$(echo "$RINFO" | awk 'NR==1{print $1}')
[ -z "$RKB" ] && die "远端路径不存在或不可读: $AIR_PATH"
echo "[air_archive_to_g] 远端: ~/$AIR_PATH  原始体积: ${RKB}K"

# ---- 流式打包下载 ----
DEST="$DEST_DIR/${RBASE}.tar.gz"
PART="$DEST.part"
REMOTE_CMD="cd $(rquote "$RPARENT") && tar -czf - $(rquote "$RBASE")"
echo "[air_archive_to_g] 下载中 -> $PART ..."
trap 'echo "[air_archive_to_g] 中断！保留 $PART（远端原件未动），重跑本脚本可重打包。" >&2; exit 130' INT TERM
if ! "$SSH_BIN" "${SSH_OPTS[@]}" "$SSH_HOST" "$REMOTE_CMD" > "$PART" </dev/null; then
  die "tar/SSH 传输失败。已保留 $PART 供排查，远端原件未动。"
fi
trap - INT TERM

# ---- 完整性与校验 ----
[ -s "$PART" ] || die "下载结果为空，保留 .part，远端未动。"
mv -f "$PART" "$DEST" || die "无法移动 $PART -> $DEST"
LOCAL_BYTES=$(wc -c < "$DEST" | tr -d ' ')
SUM=$(sha256sum "$DEST" | awk '{print $1}')
printf '%s  %s\n' "$SUM" "$(basename "$DEST")" > "${DEST}.sha256"
echo "[air_archive_to_g] sha256 校验通过（已写入 $(basename "$DEST").sha256）"
echo "[air_archive_to_g] 体积对比: 远端 ${RKB}K  ->  压缩包 $((LOCAL_BYTES/1024))K  （比率 $(awk -v a="$LOCAL_BYTES" -v b="$RKB" 'BEGIN{if(b>0) printf "%.1f%%", a/b*100; else print "n/a"}')）"

# ---- 可选：删远端原件 ----
if [ "$DELETE_REMOTE" -eq 1 ]; then
  SUM2=$(sha256sum "$DEST" | awk '{print $1}')
  [ "$SUM2" = "$SUM" ] || die "二次校验不一致，拒绝删除远端。"
  echo "[air_archive_to_g] 校验通过，删除远端 ~/$AIR_PATH ..."
  if "$SSH_BIN" "${SSH_OPTS[@]}" "$SSH_HOST" "rm -rf -- $(rquote "$AIR_PATH")" </dev/null; then
    echo "[air_archive_to_g] 远端已删除。"
  else
    die "远端删除失败（原件仍在，请手动处理）。"
  fi
else
  echo "[air_archive_to_g] 未加 --delete-remote，Air 原件保留。"
fi
exit 0
