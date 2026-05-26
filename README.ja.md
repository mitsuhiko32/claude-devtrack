# claude-devtrack

> Claude Codeチームの「なぜこの設計にしたか」が自動で残る。

**claude-devtrack** はチームメンバーが作業するたびに設計の意思決定を自動記録し、週次のマネージャーダッシュボードに反映します。PRステータス・マイルストーン進捗・未解決課題が一画面で把握できます。

追加ツール不要。認証情報不要。Claude Code と Git だけ。

---

## 解決する問題

- *「なんでBさんこの設計にしてるん？」* → 本人に聞くしかない
- 設計の意思決定が人の頭の中にしか存在しない
- 新メンバーのキャッチアップに何週間もかかる
- ドキュメントは書いた瞬間から陳腐化する
- マネージャーが月曜の朝に進捗確認で時間を取られる

## 仕組み

```
メンバーが普通にClaude Codeで作業
        ↓
ファイル編集後にPostToolUse hookが発火
        ↓
会話から設計の経緯を自動抽出
        ↓
.devtrack/ファイル名.md を自動更新
        ↓
Gitにコミット → チーム全員と共有
```

毎週月曜日にGitHub Actionsが差分とGitHub APIのデータを読み込み、マネージャーダッシュボードをGitHub Pagesに自動公開します。AWSもAPIキーも不要。`GITHUB_TOKEN`はActionsが自動で持っています。

---

## クイックスタート

**1. hookをプロジェクトに追加**

```bash
mkdir -p .claude/hooks

curl -o .claude/hooks/post-tool-use.sh \
  https://raw.githubusercontent.com/mitsuhiko32/claude-devtrack/main/hooks/post-tool-use.sh

chmod +x .claude/hooks/post-tool-use.sh
```

**2. .devtrackignoreを追加**

```bash
curl -o .devtrackignore \
  https://raw.githubusercontent.com/mitsuhiko32/claude-devtrack/main/.devtrackignore
```

**3. Claude Codeでhookを有効化**

`.claude/settings.json` に追記：

```json
{
  "hooks": {
    "PostToolUse": [".claude/hooks/post-tool-use.sh"]
  }
}
```

**4. ダッシュボードを設定（任意）**

```bash
mkdir -p .github/workflows

curl -o .github/workflows/claude-devtrack.yml \
  https://raw.githubusercontent.com/mitsuhiko32/claude-devtrack/main/.github/workflows/dashboard.yml
```

リポジトリの `Settings → Pages → Source` を `GitHub Actions` に変更。

以上です。あとは普通にClaude Codeで作業するだけで `.devtrack/` が自動生成されます。

---

## .devtrack ファイルのフォーマット

意図的に短く。3項目・各1〜3行が原則。

```markdown
# src/api/auth.py

## 理由
セッション管理を採用。JWT即時失効不可のため却下。

## 変更
- 2026-05-20 B: JWT→セッション管理に変更

## 要確認
- セッション有効期限24h、要検討
```

- **理由**・**変更** はhookが自動生成
- **要確認** は任意で手動追記可
- `## 要確認` の内容はダッシュボードの未解決課題に直接反映

---

## .devtrackignore

どのファイルを追跡するかを制御します。`.gitignore` と同じ書式。

**追跡対象（デフォルト）:** `src/api/`, `src/services/`, `src/models/`, `src/auth/`, `src/middleware/`, `infra/`, `db/`, `migrations/`, `config/`, `*.tf`

**追跡対象外（デフォルト）:** `node_modules/`, `dist/`, `__pycache__/`, `*.lock`, `test/`, `spec/`, `src/components/`, `src/pages/`, `docs/`

---

## マネージャーダッシュボード

GitHub Pagesに週次公開。GitHub API + `.devtrack/` 差分から生成。

**表示内容:**
- マイルストーン進捗と遅延インジケーター
- PRステータス（レビュー待ち・変更要求・承認済み・Draft）
- 未解決課題（`## 要確認` から自動マッピング）
- 前週との差分

**コスト:** 無料。認証情報の設定は不要 — `GITHUB_TOKEN` はGitHub Actionsが自動で保持

**更新タイミング:**
- 自動：毎週月曜日（GitHub Actions）
- 手動：GitHub ActionsタブからWorkflow dispatchで即時実行

---

## ダッシュボード生成の流れ

```
git diff HEAD~7 -- .devtrack/    ← 前週からの差分のみ処理
        +
GitHub API                        ← PR・マイルストーン・Issues取得
        ↓
generate_dashboard.py
        ↓
docs/index.html → GitHub Pages公開
```

---

## ロードマップ

- [x] PostToolUse hook → `.devtrack/` 自動生成
- [x] `.devtrackignore` 対応
- [x] 週次ダッシュボード（GitHub Actions + GitHub Pages）
- [x] マイルストーン進捗 + PRステータス
- [x] `## 要確認` から未解決課題を自動マッピング
- [ ] 滞留アラート（5日以上閾値）
- [ ] オンボーディングカバレッジスコア
- [ ] Claude Desktop連携（MCPサーバ）

---

## ライセンス

MIT
