# 診断の質問番号と回答履歴に対応する内部状態を管理する。
"""画面表示とは独立して、おすすめ診断（Q1〜Q5）の進行と回答を管理する。"""

# 必要なライブラリを読み込む
from datetime import date

# 診断ロジックとジャンル管理の機能を読み込む
from .diagnosis_v16 import leaders, recommend, tag_options, tie_options
from .genre_service import get_genres, get_subgenres


# おすすめ診断の進行と回答内容を管理するクラス
class DiagnosisSession:

    # 診断に必要な書籍データ・設定・基準年を初期設定する
    def __init__(self, books, master, periods, *, as_of=None, rng=None):
        self.books = books
        self.master = master
        self.periods = tuple(periods)
        self.as_of = date.today().year if as_of is None else as_of
        self.rng = rng
        self.reset()

    # 診断の質問番号・回答内容・結果を初期化する
    def reset(self):
        self.step = 1
        self.genre = None
        self.subgenre = None
        self.tags = ()
        self.years = None
        self.tie_tags = []
        self.result = None

    # 現在の質問番号に応じた選択肢を取得する
    def options(self):
        if self.step == 1:
            return get_genres(self.master)
        if self.step == 2:
            return get_subgenres(self.master, self.genre)
        if self.step == 3:
            return tag_options(self.books, self.genre, self.subgenre)
        if self.step == 4:
            return list(self.periods)
        if self.step == 5:
            return list(self.tie_tags)
        return []

    # ユーザーの回答を受け取り、次の質問へ進める
    def answer(self, value):

        # Q3は複数のタグを選択できるため、専用の処理を呼び出す
        if self.step == 3:
            self._answer_tags(value)
            return

        # 診断完了状態でanswer()が呼ばれた場合はエラーにする
        if self.step == 6:
            raise ValueError("Reset the completed diagnosis before answering again")

        # Q5で追加タグを指定しない場合は、そのまま診断を完了する
        if self.step == 5 and value is None:
            self._finish()
            return

        # 現在の質問の選択肢に含まれない回答を拒否する
        if value not in self.options():
            raise ValueError(f"Invalid answer for Q{self.step}")

        # Q1：選択したジャンルを保存し、Q2へ進む
        if self.step == 1:
            self.genre = value
            self.step = 2

        # Q2：選択したサブジャンルを保存し、Q3へ進む
        elif self.step == 2:
            self.subgenre = value
            self.step = 3

        # Q4：出版時期の希望を確認し、推薦候補を絞り込む
        elif self.step == 4:
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError("Invalid publication preference")

            self.years = value

            # これまでの回答を基に、推薦順位が最上位の書籍を取得する
            candidates = leaders(
                self.books, self.genre, self.subgenre, self.tags, self.years, self.as_of
            )

            # 最上位の候補をさらに絞り込むための追加タグを取得する
            self.tie_tags = tie_options(candidates, self.tags)

            # 追加タグの候補があればQ5へ進み、なければ診断を完了する
            if self.tie_tags:
                self.step = 5
            else:
                self._finish()

        # Q5：選択した追加タグを使って診断を完了する
        else:
            self._finish(tie_tag=value)

    # Q3で選択されたタグが有効な回答か確認する
    def _answer_tags(self, tags):
        available = self.options()["counts"]

        # データ型・選択数・選択可能なタグ・重複の有無を確認する
        if (
            not isinstance(tags, (list, tuple))
            or len(tags) > 3
            or any(not isinstance(tag, str) or tag not in available for tag in tags)
            or len(set(tags)) != len(tags)
        ):
            raise ValueError("Choose zero to three distinct available tags")

        # 選択したタグをタプルとして保存し、Q4へ進む
        self.tags = tuple(tags)
        self.step = 4

    # すべての回答を推薦ロジックに渡し、診断結果を取得する
    def _finish(self, tie_tag=None):
        self.result = recommend(
            self.books,
            self.genre,
            self.subgenre,
            tags=self.tags,
            years=self.years,
            as_of=self.as_of,
            tie_tag=tie_tag,
            rng=self.rng,
        )

        # 質問番号を6に設定し、診断完了の状態にする
        self.step = 6
