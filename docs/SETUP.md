> ★最新版：セットアップは同梱の『セットアッププロンプト_v2.md』を使ってください（SSH認証・push堅牢化・投稿ルールを反映済み）。

# Threads運用システム スターターキット（他の人が自分のアカウントで使う版）

このキットは **Threads自動投稿＋KPIダッシュボード** の仕組みを、あなた（受け取った人）自身のアカウントで動かすためのテンプレート一式です。
**鍵やデータは入っていません。**すべて自分のものを用意します。

---

## 中身
```
threads_starter_kit/
├── account_template/   ← 1アカウント分のひな型（scripts＋空.env＋投稿キット）
├── kpi_input.py        ← 手入力KPIをダッシュボードに反映するコマンド
└── SETUP.md            ← この手順書
```
`account_template` を、運用したいアカウントの数だけコピーして使います（1アカ=1フォルダ）。

---

## 事前に自分で用意するもの（3つ）
1. **Notion**：アカウント＋インテグレーション（シークレット鍵）＋投稿を作る親ページ
2. **Threads**：Meta開発者アプリで発行する長期アクセストークン（`threads_content_publish`）
3. **GitHub**：ダッシュボード公開用のPublicリポジトリ＋Personal Access Token(`repo`)

---

## セットアップの流れ

### 1. キットを置く
`~/業務/` の下に `threads_starter_kit` を置き、`account_template` を自分のアカ名でコピー：
例）`~/業務/threads_myaccount/`

### 2. Claude Code を開いて、次のプロンプトを貼る

```
このMacで、Threads運用システムのスターターキット（~/業務/threads_myaccount）を、私のアカウント用にセットアップして。順に進めて、各ステップ前に何をするか一言添えて。破壊的操作はしない。

【私のアカウント情報】
- アカウント名：（例）〇〇
- コンセプト／ターゲット：〇〇
- 発信ジャンル：〇〇
- NGワード：〇〇 → 〇〇に置き換え

やること：
1. フォルダ内の .py / .md にある "__YOUR_HOME__/業務" を、このMacの実パス（$HOME/業務）に一括置換。ACCT = "X" は私のアカ識別子に。
2. CLAUDE.md と 投稿キット/01_自分のアカウント設定 を、上のアカウント情報で埋める。
3. 依存インストール：pip3 install requests python-dotenv
4. .env に私が用意した鍵を入れる場所を案内（NOTION_API_KEY / THREADS_ACCESS_TOKEN / NOTION_PARENT_PAGE_ID）。鍵は私が貼る。
5. setup_notion.py で Notionの投稿管理DB・リサーチDBを作成 → 出たIDを .env に。
6. gen_dashboard.py の BRAND / TITLE / RAW_DATA_URL(自分のGitHub) / LS_PREFIX を私用に変えて index.html を生成。GitHubへ公開する手順（リポ作成＋PAT）を案内。
7. cron を install_cron 用の行を作って、バックアップ→重複チェック→追記の安全方式で登録。
8. 疎通テスト：python3 -c "from main import list_recent_posts; print(list_recent_posts()[:1])"
9. 最後に、要手動対応（鍵・GitHub認証・Macのスリープ）を箇条書きでまとめて。
```

### 3. 運用開始
セットアップ後は Claude Code に「投稿作って」と言えば8案が出ます。選ぶ→投稿・予約→cronで自動投稿→ダッシュボード自動更新。

---

## 安全の注意（重要）
- **`.env` の鍵は自分だけのもの。** 元の持ち主（かずき）の鍵は入っていません。他人に渡さないこと。
- ダッシュボードは **GitHub Pagesで公開＝URLを知る人は誰でも閲覧可**。数字を見せたくないならURLを共有しない。
- Threadsへの投稿は自分のアカウントに対してのみ。トークンは他人と共有しない。

---

## 補足：うまく動かないとき
- パスの旧プレースホルダが残っていないか：`grep -rn "__YOUR_HOME__" ~/業務/threads_myaccount`
- GitHubへ push できない → リポのremoteとPAT認証を確認
- cronが動かない → Macがスリープ中は動かない（起きている時のみ）
