"""アカウント固有の設定を1か所にまとめる。

元キットは .py の中にMacの絶対パス（__YOUR_HOME__/業務/...）を直書きしていたが、
それだとMacを変えたりリポジトリをcloneし直すたびに全ファイルを書き換えることになる。
ここでは「リポジトリの場所」を基準に自動解決し、上書きしたい値だけ .env で指定する。
"""
import os
from dotenv import load_dotenv

# このファイルが置かれているディレクトリ＝アカウント作業フォルダ
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))


def _env(key, default=""):
    """.env にキーだけあって値が空（例 `GITHUB_USER=`）のときも「未設定」として扱う。"""
    value = os.getenv(key)
    return value.strip() if value and value.strip() else default


# アカウント識別子。export_kpi.py が書き出すJSONのファイル名に使う（kpi_data_<ACCT>.json）
ACCT = _env("ACCT", "A")

# ダッシュボード公開リポジトリのローカルパス。
# 既定は「このリポジトリの隣に kpi_dashboard_site がある」前提。
SITE_DIR = _env("SITE_DIR", os.path.join(os.path.dirname(BASE_DIR), "kpi_dashboard_site"))

# 書き出すKPI JSONのファイル名（ダッシュボードのRAW_DATA_URLと必ず一致させる）
KPI_DATA_FILENAME = _env("KPI_DATA_FILENAME", f"kpi_data_{ACCT}.json")
KPI_DATA_PATH = os.path.join(SITE_DIR, KPI_DATA_FILENAME)

# ダッシュボードの見た目まわり
BRAND = _env("DASHBOARD_BRAND", "【アカウント名を .env の DASHBOARD_BRAND に入れる】")
TITLE = _env("DASHBOARD_TITLE", f"Threads運用アナリティクス｜{BRAND}")
LS_PREFIX = _env("DASHBOARD_LS_PREFIX", f"{ACCT.lower()}_kpi_")

# ダッシュボードが読みに行くJSONのURL（GitHub Pages / raw.githubusercontent.com）
GITHUB_USER = _env("GITHUB_USER")
GITHUB_DASHBOARD_REPO = _env("GITHUB_DASHBOARD_REPO")
RAW_DATA_URL = _env("RAW_DATA_URL")
if not RAW_DATA_URL and GITHUB_USER and GITHUB_DASHBOARD_REPO:
    RAW_DATA_URL = (
        f"https://raw.githubusercontent.com/{GITHUB_USER}/"
        f"{GITHUB_DASHBOARD_REPO}/main/{KPI_DATA_FILENAME}"
    )

# ダッシュボードHTMLのひな型（sns-kpi-dashboardスキルに同梱されているファイル）
DASHBOARD_TEMPLATE = os.path.expanduser(
    _env(
        "DASHBOARD_TEMPLATE",
        "~/.claude/skills/sns-kpi-dashboard/assets/dashboard_template.html",
    )
)


def require_env(*keys):
    """必要な鍵が .env に入っているか確認する。

    未設定のままAPIを叩くと `/v1/databases//query` のような壊れたURLを投げて
    読みにくいスタックトレースで落ちるので、その手前で止める。
    """
    missing = [k for k in keys if not _env(k)]
    if missing:
        raise SystemExit(
            "❌ .env の設定が足りません: " + " / ".join(missing) + "\n"
            f"   {os.path.join(BASE_DIR, '.env')} を開いて埋めてください（手順は README.md）。"
        )
