#!/usr/bin/env bash
# Mac（このリポジトリを置いた実機）でcronを登録する。
#   バックアップ → 重複チェック → 追記 の順で、既存のcrontabは壊さない。
#
# 使い方:
#   bash scripts/install_cron.sh          # 追加される内容を表示するだけ（dry-run）
#   bash scripts/install_cron.sh --apply  # 実際に登録する
#
# 解除したいときは crontab -e で該当行を消すか、バックアップから戻す。
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$(command -v python3)"
TAG="# threads-kit:${REPO_DIR}"
LOG_DIR="${REPO_DIR}/logs"

if [ -z "${PY}" ]; then
  echo "❌ python3 が見つかりません" >&2
  exit 1
fi

read -r -d '' LINES <<EOF || true
${TAG}
*/5 8-23 * * * cd ${REPO_DIR} && ${PY} post_scheduled.py >> ${LOG_DIR}/post_scheduled.log 2>&1 ${TAG}
0,30 8-23 * * * cd ${REPO_DIR} && ${PY} sync_metrics.py >> ${LOG_DIR}/sync_metrics.log 2>&1 ${TAG}
30 23 * * * cd ${REPO_DIR} && ${PY} export_kpi.py >> ${LOG_DIR}/export_kpi.log 2>&1 ${TAG}
0 9 1,15 * * cd ${REPO_DIR} && ${PY} refresh_token.py >> ${LOG_DIR}/refresh_token.log 2>&1 ${TAG}
EOF

echo "── 登録するcron ──"
echo "${LINES}"
echo "──────────────────"

if [ "${1:-}" != "--apply" ]; then
  echo
  echo "（dry-run です。実際に登録するには --apply を付けてください）"
  exit 0
fi

mkdir -p "${LOG_DIR}"

CURRENT="$(crontab -l 2>/dev/null || true)"

BACKUP="${REPO_DIR}/logs/crontab.backup.$(date +%Y%m%d-%H%M%S)"
printf '%s\n' "${CURRENT}" > "${BACKUP}"
echo "🗂  既存crontabをバックアップ: ${BACKUP}"

if printf '%s\n' "${CURRENT}" | grep -qF "${TAG}"; then
  echo "ℹ️  このリポジトリ用のcronは登録済みです（重複追加はしません）"
  echo "   入れ直すときは crontab -e で ${TAG} の行を消してから再実行してください。"
  exit 0
fi

{ printf '%s\n' "${CURRENT}"; printf '%s\n' "${LINES}"; } | grep -v '^$' | crontab -
echo "✅ cronを登録しました。確認: crontab -l"
echo "⚠️  Macがスリープ中はcronは動きません（起きている時のみ）。"
