# Threads運用システム

Notionで投稿を管理 → cronでThreadsに自動投稿 → メトリクスを同期 → KPIダッシュボードに反映、までを回す一式。
元キット（`はるかさん_Threads運用キット`）をこのリポジトリ用に組み直したもの。手順書の原本は `docs/` にある。

## 構成

| ファイル | 役割 |
|---|---|
| `config.py` | パス・アカウント識別子・ダッシュボード設定を `.env` から読む（**Mac絶対パスの直書きを廃止**） |
| `main.py` | Notion／Threads APIの共通関数。投稿保存・メトリクス取得・投稿 |
| `setup_notion.py` | 投稿管理DBとリサーチDBをNotionに作る（初回1回だけ） |
| `post_scheduled.py` | cronから5分ごと。時刻が来た未投稿を投稿する |
| `sync_metrics.py` | cronから30分ごと。Threadsの数値をNotionに同期する |
| `export_kpi.py` | Notion → `kpi_data_<ACCT>.json` に書き出して、ダッシュボードrepoへpush |
| `gen_dashboard.py` | ダッシュボードの `index.html` を生成 |
| `deploy_dashboard.py` | 手元のHTMLをダッシュボードrepoへ配置してpush |
| `kpi_input.py` | 手入力KPI（オプチャ数・アポ数）をダッシュボードに反映 |
| `refresh_token.py` | Threadsの長期トークンを更新（月2回） |
| `scripts/install_cron.sh` | cronを安全に登録（バックアップ→重複チェック→追記） |
| `投稿キット/` | 投稿を作るためのテンプレ・ライティングルール・記入例 |

## セットアップ

### 1. 取ってくる（Macで）

```bash
git clone <このリポジトリ> threads
cd threads
pip3 install -r requirements.txt
```

### 2. 鍵を入れる

```bash
cp .env.example .env   # 既にある場合は不要
```

`.env` を開いて埋める。**`.env` は `.gitignore` 済み。GitHubには上げないこと。**

| 変数 | どこで取る |
|---|---|
| `NOTION_API_KEY` | https://www.notion.so/my-integrations でインテグレーションを作る |
| `NOTION_PARENT_PAGE_ID` | DBを作りたい親ページのURL。**その親ページをインテグレーションに「接続」しておく** |
| `THREADS_ACCESS_TOKEN` | Meta開発者アプリの長期トークン（`threads_content_publish` 権限つき） |
| `THREADS_USER_ID` | 同上 |
| `ACCT` | このアカウントの識別子（既定 `A`）。書き出すJSONのファイル名に使う |

### 3. NotionのDBを作る

```bash
python3 setup_notion.py
```

表示された2つのIDを `.env` の `NOTION_DATABASE_ID` / `NOTION_RESEARCH_DB_ID` に貼る。

投稿DBの列は固定（コードが日本語のプロパティ名を直接参照している。変えると動かない）:
`リンク 1`(title) / `投稿文` / `投稿日`(date) / `時間帯`(select) / `投稿済み`(checkbox) /
`投稿URL`(url) / `インプレッション` / `いいね数` / `コメント数` / `メモ`

### 4. 疎通テスト（投稿はしない）

```bash
python3 -c "from main import list_recent_posts; print(list_recent_posts()[:1])"
```

### 5. アカウント設定を書く

- `CLAUDE.md` のアカウント情報
- `投稿キット/01_自分のアカウント設定/01_profile.md` と `07_ng-rules.md`
- `投稿キット/01_自分のアカウント設定/04_domain/` に自分のジャンルの知識を追加していく

書き方は `投稿キット/04_記入例（美容アカウント）/` を参考にする。

### 6. ダッシュボード（GitHub Pages）

1. 公開用のPublicリポジトリを作る（1アカ1リポ推奨）
2. このリポジトリの**隣**にcloneする（既定の `SITE_DIR`。別の場所なら `.env` の `SITE_DIR` で指定）
3. `.env` の `GITHUB_USER` / `GITHUB_DASHBOARD_REPO` / `DASHBOARD_BRAND` を埋める
4. `python3 gen_dashboard.py` で `index.html` を生成 → commit & push
5. リポジトリ設定 → Pages を有効化

> `gen_dashboard.py` は `sns-kpi-dashboard` スキルの `dashboard_template.html` を読む。
> 手元にない場合は `.env` の `DASHBOARD_TEMPLATE` でひな型の場所を指定する。

### 7. cronのgit認証は必ずSSHデプロイキーにする（最重要）

macOSのcronはkeychainにアクセスできないので、HTTPS＋osxkeychainのpushは**必ず失敗する**
（`could not read Username` / `terminal prompts disabled`）。ダッシュボードrepoで:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/<repo>_deploy -N "" -C "<repo>-cron-deploy"
ssh-keyscan github.com >> ~/.ssh/known_hosts

cd <ダッシュボードrepo>
git config core.sshCommand "ssh -i ~/.ssh/<repo>_deploy -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new"
git remote set-url origin git@github.com:<user>/<repo>.git
```

`~/.ssh/<repo>_deploy.pub` の中身を、GitHubのリポジトリ設定 → Deploy keys →
**「Allow write access」をONにして登録**する。疎通確認:

```bash
ssh -i ~/.ssh/<repo>_deploy -T git@github.com   # "successfully authenticated" が出ればOK
```

### 8. cron登録

```bash
bash scripts/install_cron.sh          # 追加される内容を表示するだけ
bash scripts/install_cron.sh --apply  # 実際に登録
```

登録される4本:

| 頻度 | スクリプト |
|---|---|
| `*/5 8-23 * * *` | `post_scheduled.py`（予約投稿） |
| `0,30 8-23 * * *` | `sync_metrics.py`（メトリクス同期） |
| `30 23 * * *` | `export_kpi.py`（保険の全体書き出し） |
| `0 9 1,15 * *` | `refresh_token.py`（トークン更新） |

ログは `logs/` に出る（gitignore済み）。既存のcrontabは実行前に `logs/crontab.backup.*` に退避される。

## 運用の鉄則

`CLAUDE.md` にまとめてある。特に:

- **投稿日は必ず時刻付きdatetime（+09:00）**。日付だけだとcronが拾わない
- 投稿時刻は端数をずらす（21:14, 22:26 など）
- 金額に「円」を付けない／「稼ぐ・副業」等の金銭ワードを使わない（Threadsが表示抑制する）
- スレッドは単独行 `---` で分割
- **ライブ投稿は毎回、本人の明示的なOKを取ってから**

## トラブル時

| 症状 | 見るところ |
|---|---|
| サイトが更新されない | `SITE_DIR/DEPLOY_FAILED.flag`。SSH鍵・Deploy key・remoteを点検。溜まったcommitは `git push` で一括反映 |
| 投稿が出ない | Notionの「投稿日」が時刻付き（`T` を含む）か確認 |
| Threads投稿が400 `API access blocked` | Meta開発者アプリのステータス・制限・権限を確認（トークン更新では直らない） |
| cronが動かない | Macがスリープ中は動かない（起きている時のみ） |

## 元キットからの変更点

- Mac絶対パス（`__YOUR_HOME__/業務/...`、前所有者の `/Users/...`）を全廃し、`config.py` + `.env` に集約
- `sync_metrics.py` が別アカウントのフォルダ（`threads_posts`）を `sys.path` に入れていたのを、自分のフォルダを見るよう修正
- `export_kpi.py` の出力ファイル名と `gen_dashboard.py` の `RAW_DATA_URL` が食い違っていたのを、`KPI_DATA_FILENAME` で一致させた
- ダッシュボードrepo未作成の段階で `export_kpi.py` が毎回「デプロイ失敗」扱いになるのをやめ、未設定としてスキップするようにした
- `requirements.txt` に `requests` が抜けていたのを追加
- 各スクリプトが cron の作業ディレクトリに関係なく自分の隣の `.env` を読むよう修正
- `.gitignore` を追加（`.env` とKPI JSONが誤ってコミットされないように）
