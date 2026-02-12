# csv2json

CSVファイルを **JSON形式（オブジェクトの配列）** に変換するツールです。

Excel等で作成したデータをLLMや他のツールに読み込ませるために使用できます。

## 使い方

### 基本的な変換

変換するCSVファイルは `csv_files/` ディレクトリに置きます。

```bash
# デフォルトのファイル（csv_files/data.csv 等）を変換
python -m csv2json

# 特定のファイルを指定（csv_files/ から参照）
python -m csv2json input.csv
```

### 入出力を指定

```bash
python -m csv2json input.csv -o output.json
```

### 出力形式

- `json`（デフォルト）：通常のJSON配列
- `jsonl`：1行1オブジェクト（知識ベースインポート等に便利）
- `txt`：プレーンテキスト（形式チェックが厳しい環境向け）

```bash
# JSONLで出力
python -m csv2json input.csv --format jsonl -o output.jsonl

# UTF-8 BOM付きJSON（文字コード自動判定が弱い環境向け）
python -m csv2json input.csv --utf8-bom -o output.json

# プレーンテキストで出力
python -m csv2json input.csv --format txt -o output.txt
```

### オプション

| オプション | 説明 |
|-----------|------|
| `--encoding` | 入力CSVの文字コード（デフォルト: `utf-8`） |
| `--skip-rows` | ヘッダー行の前にスキップする行数（デフォルト: 自動判定） |
| `--format` | 出力形式（`json` / `jsonl` / `txt`） |
| `--indent` | JSONのインデント（デフォルト: 2） |
| `--ensure-ascii` | 非ASCII文字をエスケープして出力 |
| `--utf8-bom` | UTF-8 BOM付きで出力 |

### ファイルの配置

- 入力ファイル名のみを指定した場合、`csv_files/` ディレクトリから読み込みます
- 絶対パスや `subdir/file.csv` のようにパスを指定した場合は、そのパスをそのまま使用します
