# mandate

別のエージェントにタスクを一つ任せ、信頼できる状態を受け取ります。状態は相手が申告し、結果は自分で確認し、マンデートに書いた操作は人間が承認します。

[English](README.md) | [한국어](README.ko.md) | **日本語** | [简体中文](README.zh.md)

![mandate: 説明用の図であり、実際のアプリ画面ではありません](assets/ja/hero.png)

0.1.0 · MIT

## 使う理由

| | |
| --- | --- |
| 状態は相手が申告する | 指示ごとにランダムなコードを入れます。返信には、そのコードと4つの状態語の1つを含むレポートブロックがちょうど1つ必要です。ブロックがない、2つある、または「not completed」と書いた場合、状態は unknown です。沈黙から推測しません。 |
| 取り消せない操作は人間が承認する | マンデートに承認が必要な操作（例：支払い）を書きます。すると answer コマンドはエージェントを拒否し、approve コマンドは端末と確認コードを要求します。承認の中継を止める仕組みで、セキュリティ境界ではありません。 |
| 主張は結果ではない | 「完了」の報告で状態は claimed になります。あなたが書いたシェルチェックが通った mandate verify だけが、状態を verified にします。チェックのないマンデートは verified になりません。 |

## クイックスタート

macOS または Linux、Python 3.9 以上（3.9.6 と 3.13.7 で実行）、そして標準入力で指示を受け取り返信を出力するエージェントプログラムが1つ必要です。例では Claude Code CLI（バージョン 2.1.337 で確認）を使います。エージェントプログラムの利用料金は別にかかります。コマンドはシェルに入力します。テストは macOS と、CI 上の Ubuntu で実行しています。

```text
git clone https://github.com/grow1023/mandate.git && cd mandate
python3 -m unittest discover -s tests
bin/mandate agent add reader --card "Text only. No tools." -- claude -p --safe-mode --model haiku --tools "" --no-session-persistence
echo '{"goal": "Write one haiku about an append-only ledger.", "report": "The haiku in three lines.", "evidence": ["lines: number of lines"]}' | bin/mandate new --file - --id first-task
bin/mandate run first-task --to reader
```

テストは OK で終わります。最後のコマンドは "state": "claimed" と相手が出した根拠を含む JSON を1行出力します。このマンデートにはチェックがないので、状態は claimed のままです。

## 仕組み

コマンドラインプログラムと Claude Code のスキルで構成されています。スキルはマンデートの書き方を伝え、プログラムはプロンプトに頼ってはいけない部分を担当します。

![仕組み: 説明用の図であり、実際のアプリ画面ではありません](assets/ja/architecture.png)

### 書いて送る

mandate new がマンデートを検査します。mandate run は送信の意図を台帳に記録し、エージェントのコマンドを起動して、返信からレポートブロックを1つ読み取ります。同じターンは2回送れません。

### 回答または承認

相手が質問すると、タスクは待機します。承認が不要なマンデートにはエージェントが答えられますが、その答えはどの操作も承認しません。承認が必要な場合は、端末の mandate approve だけが決定を記録します。

### 主張をチェック

「完了」の報告でタスクは claimed になります。mandate verify が、あなたが書いたシェルチェックを実行します。すべて通れば verified、1つでも失敗すれば refuted です。チェックは相手の返信からは取得しません。

## 活用例

### 別のエージェントに読み取り専用のレビューを任せる

読み取り専用のツールだけを持つ相手に、報告形式と「読んだファイル」の根拠項目を書いたマンデートを送ります。このリポジトリも最初の公開前に、この方法で2回レビューしました。

### エージェントが作ったファイルを自分のチェックで確認する

マンデートにファイル名と test -s report.md のようなチェックを書きます。相手は完了を主張し、判定は mandate verify が行います。

### お金がかかる可能性のあるタスク

needs_approval に "payment" を書きます。相手は支払いの前に止まって質問しなければなりません。タスクを送ったエージェントは、あなたの代わりに答えられません。決定はあなたが端末で mandate approve を使って行います。

![状態は相手が申告する: 説明用の図であり、実際のアプリ画面ではありません](assets/ja/gallery-1.png)

![取り消せない操作は人間が承認する: 説明用の図であり、実際のアプリ画面ではありません](assets/ja/gallery-2.png)

![主張は結果ではない: 説明用の図であり、実際のアプリ画面ではありません](assets/ja/gallery-3.png)

## 制約とプライバシー

- mandate は、確認せずに行動する相手を止められません。そのような相手には権限を減らしてください。読み取り専用のツール、サンドボックス、支払いのできないアカウントなどです。

- 人間による承認の仕組みは、端末のないシェルからの承認の中継を止めます。自分で疑似端末を作るプログラムは通過できます。これはセキュリティ境界ではありません。

- macOS と Linux のみ対応です。ファイルロック、プロセスグループ、制御端末、ps を使うためです。テストは macOS と CI 上の Ubuntu で通ります。実際のエージェントプログラムを相手に実行したのは macOS だけです。Windows には対応していません。

- 台帳は、各マンデート、返信の全文、各回答を ~/.mandate（または MANDATE_HOME）に平文で保存し、権限は 0700 と 0600 です。mandate 自体はネットワークに何も送信しません。登録したエージェントプログラムは、指示を自分のサービスへ送信します。

- needs_approval リストのないマンデートには、人間が承認するステップがありません。リスク検査は、タスクの文にリスクを示す語があると制限の記入を求めます。韓国語と英語のキーワードを探す方式なので、言い換えた表現は見逃します。見逃したときに効く規則は指示文にあります。取り消せない操作は、needs_approval に書かれていない限り禁止、という規則です。この規則は、相手が指示に従う場合にのみ有効です。

- パネル、バックグラウンドサービス、ホスト型アシスタント用のアダプターはありません。エージェントは、標準入力で指示を受け取り返信を出力するコマンドであれば何でも構いません。run を1回実行するとそのコマンドが1回起動し、その費用は利用者の負担です。

## 検証状況

- **実行確認済み**: macOS の Python 3.9.6 と Python 3.13.7 で、56 個のテストが通ります。CI では、Ubuntu の Python 3.9 と 3.13、macOS の Python 3.13 で通ります。
- **実行確認済み**: 41 個のガードをコードのコピーで1つずつ無効にし、そのたびに対応するテストが失敗しました。python3 tests/check_guards.py で再確認できます。
- **実行確認済み**: Claude Code CLI を相手に、3つのフローを実行しました。質問と回答、ファイルとチェック、そしてエージェントの回答と承認が拒否される承認必須のタスクです。上のクイックスタートも、新しくクローンしたコピーで実行しました。
- **文書に記載**: 公開前に、独立したレビューを1回、mandate 自体を通したレビューを2回受けました。修正した項目にはテストがあり、残った項目は既知の制限として記載しています。
- **文書に記載**: 未確認の項目：Linux で実際のエージェントプログラムを相手にした実行、人が実際の端末ウィンドウで mandate approve を入力する場合、Claude Code CLI 以外の相手、対話型の Claude Code セッションでスキルを最初から最後まで使う場合、そして日本語と中国語の文章のネイティブによる確認です。

## 次のステップ

状態遷移、レポートブロック、人間による承認の仕組みの限界は docs/DESIGN.md にあります。Claude Code では、claude --plugin-dir の後にこのリポジトリのパスを指定してスキルを読み込みます。不具合を報告するときは、実行したコマンドと出力された JSON の1行をそのまま書いてください。mandate は fivetaku の oheasy（MIT）の分析から始まりました。このリポジトリに oheasy のコードは含まれていません。

<details>
<summary>根拠一覧</summary>

[JSON](docs/showcase/sources.json)

- `ev-problem`: `docs/DESIGN.md`, L3–L15 (文書に記載)
- `ev-sources`: `docs/DESIGN.md`, L17–L25 (文書に記載)
- `ev-states`: `docs/DESIGN.md`, L27–L61 (文書に記載)
- `ev-report-block`: `docs/DESIGN.md`, L63–L72 (文書に記載)
- `ev-gate-design`: `docs/DESIGN.md`, L74–L84 (文書に記載)
- `ev-claims`: `docs/DESIGN.md`, L86–L90 (文書に記載)
- `ev-stop`: `docs/DESIGN.md`, L92–L98 (文書に記載)
- `ev-review`: `docs/DESIGN.md`, L144–L146 (文書に記載)
- `ev-limits`: `docs/DESIGN.md`, L148–L159 (文書に記載)
- `ev-lint`: `mandate/contract.py`, L76–L107 (実行確認済み)
- `ev-render`: `mandate/contract.py`, L124–L175 (実行確認済み)
- `ev-parse`: `mandate/contract.py`, L182–L218 (実行確認済み)
- `ev-gate-code`: `mandate/gate.py`, L14–L45 (実行確認済み)
- `ev-answer-refusal`: `mandate/cli.py`, L59–L71 (実行確認済み)
- `ev-run`: `mandate/runner.py`, L118–L193 (実行確認済み)
- `ev-verify`: `mandate/runner.py`, L213–L237 (実行確認済み)
- `ev-ledger`: `mandate/ledger.py`, L61–L106 (実行確認済み)
- `ev-tests`: `tests/test_mandate.py`, L1–L5 (実行確認済み)
- `ev-guards`: `tests/check_guards.py`, L2–L7 (実行確認済み)
- `ev-verification`: `docs/VERIFICATION.md`, L10–L36 (実行確認済み)
- `ev-not-verified`: `docs/VERIFICATION.md`, L42–L48 (文書に記載)
- `ev-skill`: `skills/mandate/SKILL.md`, L6–L17 (文書に記載)
- `ev-version`: `mandate/__init__.py`, L2–L2 (コード確認済み)
- `ev-license`: `LICENSE`, L1–L3 (コード確認済み)
- `ev-ci`: `docs/VERIFICATION.md`, L18–L22 (実行確認済み)

- `declared-state` → `ev-parse`, `ev-report-block`, `ev-tests`
- `human-gate` → `ev-gate-code`, `ev-answer-refusal`, `ev-gate-design`
- `claim-not-result` → `ev-verify`, `ev-claims`, `ev-tests`
- `send` → `ev-lint`, `ev-run`, `ev-ledger`
- `answer` → `ev-answer-refusal`, `ev-gate-code`, `ev-render`
- `verify` → `ev-verify`, `ev-claims`, `ev-states`
- `review` → `ev-verification`, `ev-review`
- `file` → `ev-verification`, `ev-verify`
- `money` → `ev-verification`, `ev-gate-design`
- `cooperative` → `ev-gate-design`, `ev-limits`
- `gate-scope` → `ev-gate-design`
- `platform` → `ev-ci`, `ev-not-verified`
- `privacy` → `ev-ledger`
- `lint` → `ev-lint`, `ev-gate-design`
- `scope` → `ev-limits`
- `tests` → `ev-tests`, `ev-verification`, `ev-ci`
- `guards` → `ev-guards`, `ev-verification`
- `real-runs` → `ev-verification`
- `reviews` → `ev-review`, `ev-limits`
- `not-verified` → `ev-not-verified`
- `quickstart` → `ev-verification`, `ev-tests`

</details>
