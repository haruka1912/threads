"""scratchpad/ローカルのダッシュボードHTML（Artifact形式・骨格なし）を
GitHub Pages用に<!doctype html>骨格でラップしてkpi_dashboard_siteへ配置し、commit&pushする。"""
import subprocess, sys, os

from config import SITE_DIR

HEAD = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
</head>
<body>
"""
FOOT = "\n</body>\n</html>\n"


def deploy(src_path, message="update dashboard"):
    with open(src_path, encoding="utf-8") as f:
        content = f.read()
    if content.lstrip().lower().startswith("<!doctype"):
        wrapped = content  # すでに骨格つき
    else:
        wrapped = HEAD + content + FOOT
    dest = os.path.join(SITE_DIR, "index.html")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(wrapped)
    subprocess.run(["git", "add", "index.html"], cwd=SITE_DIR, check=True)
    commit = subprocess.run(["git", "commit", "-m", message], cwd=SITE_DIR, capture_output=True, text=True)
    if commit.returncode == 0:
        subprocess.run(["git", "push"], cwd=SITE_DIR, check=True)
        print("✅ デプロイ完了")
    else:
        print("ℹ️ 変更なし")


if __name__ == "__main__":
    src = sys.argv[1]
    msg = sys.argv[2] if len(sys.argv) > 2 else "update dashboard"
    deploy(src, msg)
