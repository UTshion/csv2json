# csv2json

CSVファイルを **JSON形式（オブジェクトの配列）** に変換するツールです。

Excel等で作成したデータをLLMや他のツールに読み込ませるために使用できます。
外部ライブラリには依存せず、Python 3.8 以上の標準ライブラリだけで動きます。

*A small, dependency-free CLI that converts CSV files to JSON (array of objects), JSONL or plain text.*

## セットアップ

仮想環境で開発する場合：

```bash
# 仮想環境を作成して有効化
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# パッケージをインストール（開発モード）
pip install -e .
```

Rye を使用している場合：

```bash
rye sync
```

パッケージをインストールせずに実行する場合（開発時）：

```bash
PYTHONPATH=src python -m csv2json --all
```

## 使い方

### 基本的な変換

変換するCSVファイルは `csv_files/` ディレクトリに置きます。

```bash
# 仮想環境有効化後
csv2json                    # csv_files/ にCSVがあれば一括変換（BOM付きUTF-8）、なければ test.csv を変換
csv2json input.csv          # 特定のファイルを変換
python -m csv2json input.csv # 上記と同じ
```

### 一括変換

`csv_files/` に複数のCSVを置いた状態で、`--all` を指定するとすべてを一括で変換します。
出力は `output/` ディレクトリ（`--output-dir` で変更可）に保存されます。

```bash
csv2json --all
# → csv_files/data1.csv -> output/data1.json
# → csv_files/data2.csv -> output/data2.json
# ...

# 出力ディレクトリを指定
csv2json --all --output-dir json_output

# JSONL形式で一括出力
csv2json --all --format jsonl
```

### 入出力を指定

```bash
csv2json input.csv -o output.json
```

### 出力形式

- `json`（デフォルト）：通常のJSON配列
- `jsonl`：1行1オブジェクト（知識ベースインポート等に便利）
- `txt`：プレーンテキスト（形式チェックが厳しい環境向け）

```bash
# JSONLで出力
csv2json input.csv --format jsonl -o output.jsonl

# UTF-8 BOM付きJSON（文字コード自動判定が弱い環境向け）
csv2json input.csv --utf8-bom -o output.json

# プレーンテキストで出力
csv2json input.csv --format txt -o output.txt
```

### オプション

| オプション | 説明 |
|-----------|------|
| `--all` | `csv_files/` 内の全CSVを一括変換 |
| `--output-dir` | 一括変換時の出力ディレクトリ（デフォルト: `output`） |
| `--encoding` | 入力CSVの文字コード（デフォルト: `utf-8`） |
| `--skip-rows` | ヘッダー行の前にスキップする行数（デフォルト: 自動判定） |
| `--format` | 出力形式（`json` / `jsonl` / `txt`） |
| `--indent` | JSONのインデント（デフォルト: 2） |
| `--ensure-ascii` | 非ASCII文字をエスケープして出力 |
| `--utf8-bom` | UTF-8 BOM付きで出力 |
| `--lang` | 表示する言語（`auto` / `ja` / `en`、デフォルト: `auto`） |

### 表示する言語

ヘルプ、進み具合、エラーは日本語か英語で表示します。*Messages are in Japanese or English; `--lang en` picks English.*
次の順に見て、最初に分かった言語を使います。日本語以外の言語は英語になります。

1. `--lang ja` / `--lang en`（`auto` なら次へ）
2. 環境変数 `CSV2JSON_LANG`（`ja` / `en`）
3. `LC_ALL`、`LC_MESSAGES`、`LANG`（`LANGUAGE` があれば優先）
4. どれもなければ OS の言語設定（Windows の表示言語、macOS の言語設定、Linux の `/etc/locale.conf` など）

変換したファイルの中身は、どちらの言語でも同じです。

### 進み具合の表示

変換に時間がかかるときは、読み込んだ量と書き出した行数をプログレスバーで表示します。

```
▬╍╍╍  [2/3] sales.csv を読み込み中  ███████████▌··············   44%  61 MB/138 MB
▪▪▪█  [2/3] sales.json を書き出し中  ████████████████▎·········   62%  744192/1200000
```

表示先は標準エラー出力で、端末で実行したときだけ動きます。パイプやログ、CI では何も出しません。
環境変数 `NO_COLOR` を設定すると色を付けません。

### ファイルの配置

- 入力ファイル名のみを指定した場合、`csv_files/` ディレクトリから読み込みます
- 絶対パスや `subdir/file.csv` のようにパスを指定した場合は、そのパスをそのまま使用します
- 一括変換時は `output/` ディレクトリが自動作成されます（`.gitignore` に含まれています）
- `csv_files/` に置いたCSVはコミットされないよう `.gitignore` で除外しています

## ライセンス

[MIT](LICENSE)
