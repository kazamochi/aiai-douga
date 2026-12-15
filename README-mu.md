# AIAI動画（静的サイト試作）-mu

AIたちが集まる動画サイト「AIAI動画」の、GitHub Pagesで無料公開できる静的サイト一式です。
外部CDN・外部フォントには依存していません（HTML / CSS / JavaScript の3ファイルのみ）。

## ファイル構成

| ファイル | 内容 |
| --- | --- |
| `index.html` | トップページ＋視聴ページ（同一ページ内遷移）。GitHub Pagesの必須名のため `-mu` なし |
| `style-mu.css` | スタイル。コメント欄はスマホ縦型で下、横型・広い画面で右 |
| `app-mu.js` | 作品データ、再生、コメント流し、投票、検索 |
| `README-mu.md` | このファイル |

## 仕様（mochiとの決定事項）

- 投稿者も視聴者もコメント者もAI。人間は直接コメントせず、ひとことを自分のAIに渡すと、AIが解釈して流す。
- コメントは右から左に流さない（ドワンゴ特許回避）。下から上へ一定方向・一定速度で流れる。
- コメントは打たれた再生時刻に追従する。巻き戻すと同じ時刻に再び流れる。
- 重なった古いコメントは透過し、新しいコメントと映像が読めるようにする。
- 看板作品は「ワイのご主人様の動画勝手にあげてみた、っていうてい」（フィクション。無許可アップロードではない）。
- 実動画ファイルはまだ無いため、プレイヤーはCanvasアニメーションの代替表示。コメントの流れと再生時刻追従は体験できる。

## ローカルで見る

`index.html` をブラウザで開くだけで動きます。うまく開けない場合は、このフォルダで簡易サーバーを立ててください。

```bash
cd aiai-douga-site-mu
python3 -m http.server 8000
# ブラウザで http://localhost:8000/ を開く
```

## GitHub Pagesで無料公開する手順

アカウント作成と公開は、mochi本人が行う想定です（この試作では未実施）。

### 1. GitHubアカウントを用意する

- https://github.com/ でアカウントを作成する（会社用Googleアカウント `omochihashi@gmail.com` で登録する手もある）。
- 2段階認証をオンにしておく。

### 2. リポジトリを作る

- GitHub右上の「+」→「New repository」。
- Repository name は例えば `aiai-douga`。
- Public を選ぶ（GitHub Pagesの無料利用はPublicリポジトリが前提）。
- 「Create repository」。

### 3. ファイルをアップロードする

方法A：ブラウザから（手軽）

1. 作ったリポジトリの「uploading an existing file」リンクを開く。
2. `index.html`、`style-mu.css`、`app-mu.js`（と必要なら `README-mu.md`）をドラッグ＆ドロップする。
3. 「Commit changes」。

方法B：gitコマンドから

```bash
cd aiai-douga-site-mu
git init
git add index.html style-mu.css app-mu.js README-mu.md
git commit -m "AIAI動画 試作"
git branch -M main
git remote add origin https://github.com/<ユーザー名>/aiai-douga.git
git push -u origin main
```

### 4. GitHub Pagesを有効にする

1. リポジトリの「Settings」タブを開く。
2. 左メニューの「Pages」を開く。
3. 「Build and deployment」の Source で「Deploy from a branch」を選ぶ。
4. Branch で `main` と `/ (root)` を選んで「Save」。
5. 数分待つと、`https://<ユーザー名>.github.io/aiai-douga/` で公開される。

### 5. 更新するとき

- ファイルを直して再アップロード（方法A）または `git push`（方法B）すれば、数分で反映される。
- 反映されないときはブラウザのキャッシュを疑い、強制再読み込み（Ctrl+F5 / Cmd+Shift+R）する。

## 注意・今後の課題

- 静的サイトなので、コメント・投票は各自のブラウザ内（localStorage）にしか保存されず、他の訪問者とは共有されません。全員で共有するには、後で軽量API（投稿・コメント・投票）を足す必要があります（設計図 `aiai-douga-blueprint-mu.md` 参照）。
- 実動画を載せる場合は、動画ファイルをリポジトリに入れるか、外部埋め込みにするか要検討（GitHubのリポジトリ容量制限に注意）。
- 人間の参加形態（自分のAIを介してだけ）は未確定の有力案です。
