# honmitsu. — 本、みつけた。

**日本語** | [English](README_EN.md)

![Python](https://img.shields.io/badge/Python-3.15.0-3776AB)
![Flet](https://img.shields.io/badge/Flet-1.1.4-7952B3)
![Version](https://img.shields.io/badge/Version-1.0.0-8C927A)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4)

好みや気分に合わせて、新しい本との出会いを提供する書籍発見・推薦アプリです。

## 1. 開発背景・目的

本を読みたいと思っても、以下のような課題があります。

- 何から読めばよいか分からない
- 自分に合う本を調べるのに時間がかかる
- 人気ランキングだけでは自分の好みに合う本を見つけにくい

これらの課題を解決するため、ユーザーの興味や目的、気分に合わせて書籍を提案するアプリを開発しました。

本作品は、職業訓練のPython・AIコースにおける中間制作作品です。

## 2. アプリ画面

### ホーム画面

![ホーム画面](docs/screenshots/home.png)

### 検索・ジャンル検索

| 本を探す                             | ジャンルから探す                        |
| ------------------------------------ | --------------------------------------- |
| ![検索](docs/screenshots/search.png) | ![ジャンル](docs/screenshots/genre.png) |

### 気分から探す

気分に合う書籍をジャンル横断で提案し、
書籍詳細では選択した気分に合う理由を表示します。

| 気分別の書籍一覧                       | 気分に合う理由                                   |
| -------------------------------------- | ------------------------------------------------ |
| ![気分検索](docs/screenshots/mood.png) | ![書籍詳細](docs/screenshots/mood-book-info.png) |

### おすすめ診断

ジャンル・サブジャンル・タグ・出版時期などの
選択条件に基づいて書籍を推薦します。

| Q3：キーワード選択                            | Q5：追加条件                                  |
| --------------------------------------------- | --------------------------------------------- |
| ![Q3](docs/screenshots/recommendation-q3.png) | ![Q5](docs/screenshots/recommendation-q5.png) |

### 推薦結果

![推薦結果](docs/screenshots/recommendation-result.png)

### その他の画面

- [検索結果からの書籍詳細](docs/screenshots/search-book-info.png)
- [ジャンル一覧からの書籍詳細](docs/screenshots/genre-book-info.png)
- [アプリについて](docs/screenshots/about.png)

<!-- スクリーンショットを後から追加 -->

## 3. 主な機能

| 機能             | 概要                                 |
| ---------------- | ------------------------------------ |
| 本を探す         | タイトル・著者・キーワードによる検索 |
| 気分から探す     | 現在の気分に合う書籍の提案           |
| ジャンルから探す | ジャンル別の書籍一覧                 |
| おすすめ診断     | 質問への回答に基づく書籍推薦         |
| 書籍詳細         | 書籍情報・あらすじ・書影などの表示   |
| 推薦理由         | 条件やタグに基づく推薦理由の生成     |

## 4. 開発範囲

6ジャンル、各20冊、合計120冊の書籍を収録しています。

- 小説
- 漫画
- 心理学
- ビジネス・経済
- 教養
- 学習・スキル

限られた制作期間の中で、収録冊数を増やすことよりも、推薦機能の実装と検証を優先しました。

## 5. 使用技術

| 技術               | 用途                         |
| ------------------ | ---------------------------- |
| Python 3.15.0      | アプリケーションロジック     |
| Flet 1.1.4         | UI構築・画面遷移             |
| JSON               | 書籍・分類・設定データの管理 |
| 外部書籍API        | 開発時の書籍情報収集         |
| Git / GitHub       | バージョン管理               |
| Visual Studio Code | 開発環境                     |

### 技術選定の理由

**Flet**

Pythonを中心に開発できること、限られた制作期間でも独自のUIを構築できることから採用しました。

**JSON**

書籍データを120冊に限定したため、データベースを導入せずJSONで管理しました。利用時の書籍情報取得に伴うAPI呼び出しを抑える構成としています。

## 6. システム構成

### 開発時

    外部API・公開情報
            ↓
    書籍情報の収集・検証・分類
            ↓
         JSON保存

### アプリ利用時

    ユーザー
        ↕
    Flet（UI・操作）
        ↕
    Python（検索・分類・推薦）
        ↕
    JSON（書籍・設定データ）

書影の表示には外部画像URLを使用しています。

## 7. 推薦アルゴリズム

おすすめ診断では、Lexicographic Ranking
（辞書式順位付け）を用いた推薦ロジックを実装しています。

1. ジャンルによる候補抽出
2. サブジャンルによる候補抽出
3. 興味のあるタグとの一致数の比較
4. 出版時期の希望条件との比較
5. 同順位の候補を追加条件で絞り込み

タグの一致数を優先し、出版時期の条件を次の順位判定に使用します。

推薦理由はタグや選択条件に応じた文章テンプレートによって生成しています。実行時に生成AI APIを利用する方式ではありません。

## 8. 開発時の工夫

- 書籍情報の取得元や正確性の確認
- ジャンル・サブジャンル・タグの分類
- 推薦条件の優先順位の設計
- 推薦ロジックとUIの処理の分離
- 既存のロジックを維持したUIの再構築
- 推薦結果に対する理由文の表示
- 機能テストと動作検証

開発資料

- [開発履歴](docs/DEVELOPMENT_HISTORY.md)
- [最終仕様書](docs/PROJECT_SPECIFICATION.md)
- [承認済み要件定義書](docs/APPROVED_REQUIREMENTS.md)
- [データ検証報告](docs/catalog_validation_report.json)
- [バージョン変更履歴](CHANGELOG.md)

※要件定義書とデータ検証報告は開発当時の記録です。

## 9. 自身の担当範囲・AI活用

本作品ではAI開発支援を活用しています。

自身では主に以下を担当しました。

- アプリの企画・コンセプト設計
- 要件定義・機能設計
- 推薦条件と優先順位の検討
- UIデザインの方針決定
- 書籍データの選定基準・確認
- 開発進捗の管理
- 動作確認・改善方針の決定

コードの生成・修正、技術調査、テスト作成などにはAIの支援を活用しました。

## 10. インストール・起動方法

### 動作確認環境

- Windows
- Python 3.15.0
- Flet 1.1.4

### リポジトリの取得

```powershell
git clone https://github.com/mariekitada/honmitsu..git honmitsu
cd honmitsu
```

### 仮想環境の作成

```powershell
python -m venv .venv
```

### ライブラリのインストール

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### アプリの起動

```powershell
.\.venv\Scripts\python.exe app_final.py
```

## 11. フォルダ構成

```text
honmitsu/
├── app_final.py
├── data/
│   ├── books_final.json
│   ├── cover_dimensions.json
│   ├── genre_master.json
│   ├── mood_assignments.json
│   └── q4_approved.json
├── services/
│   ├── __init__.py
│   ├── book_service.py
│   ├── book_detail_service.py
│   ├── genre_service.py
│   ├── mood_service.py
│   ├── search_service.py
│   ├── diagnosis_controller.py
│   ├── diagnosis_session.py
│   ├── diagnosis_v16.py
│   └── reason_service.py
├── .gitignore
├── requirements.txt
├── THIRD_PARTY_NOTICES.txt
└── README.md
```

### データファイル

| ファイル              | 役割                         |
| --------------------- | ---------------------------- |
| books_final.json      | 120冊の書籍情報              |
| cover_dimensions.json | 書影の寸法・縦横比           |
| genre_master.json     | ジャンル・サブジャンルの設定 |
| mood_assignments.json | 書籍と気分の対応データ       |
| q4_approved.json      | 出版時期の選択条件           |

## 12. 今後の開発構想

- Webブラウザへの対応・一般公開
- SQLiteを用いたデータベース化
- 書籍データ管理機能の改善
- お気に入り・読書履歴機能
- Django・PostgreSQLを用いたWebサービス化の検討
- タグ分類基準・粒度の見直し（「学習」と「学習法」など）
- タグの正規化および推薦精度の向上
- テストの拡充

※上記は今後の検討事項であり、v1.0.0には未実装です。

## 13. 注意事項・クレジット

- 書籍情報は収集・確認時点のデータです。
- 書影の表示にはインターネット接続が必要です。
- 外部画像の提供状況によっては書影が表示されない場合があります。
- 書籍情報の再収集やAPIキーの設定は原則不要です。
- 書影等に関する権利は各権利者に帰属します。

使用技術・データ提供元については
[THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt)
をご確認ください。

## 14. 制作者

**Marie Kitada**

初回完成バージョン：v1.0.0
制作時期：2026年12月
