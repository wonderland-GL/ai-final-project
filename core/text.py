"""轻量语义工具：中文二元组 + 英文词 + TF-IDF 余弦。

没有网络/没有模型权重时，这是可离线运行的语义基线；
第 2 周可以把它替换成句向量模型，接口保持不变。
"""

from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = {
    "的", "了", "和", "与", "及", "在", "是", "我", "有", "对", "为", "等",
    "一个", "项目", "学生", "能力", "兴趣", "经历", "时间", "可以", "能够",
    "进行", "通过", "以及", "我们", "他们", "这个", "那个", "相关",
}

SKILL_ALIASES = {
    "python3": "python",
    "py": "python",
    "ml": "机器学习",
    "ai": "机器学习",
    "前端开发": "前端",
    "后端开发": "后端",
    "ui": "ui设计",
    "ux": "用户体验",
    "数据分析": "数据分析",
    "数据挖掘": "数据分析",
    "数据库": "数据库",
    "c++": "c++",
    "cpp": "c++",
    "统计": "统计分析",
    "数模": "数学建模",
}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def normalize_skill(skill: str) -> str:
    key = normalize(skill)
    return SKILL_ALIASES.get(key, key)


def tokenize(text: str) -> list[str]:
    """中文取二元组，英文/数字取整词；去停用词。"""
    text = normalize(text)
    tokens: list[str] = []
    for word in re.findall(r"[a-z0-9+#.]+", text):
        if len(word) > 1 and word not in STOPWORDS:
            tokens.append(word)
    for segment in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(segment) == 1:
            if segment not in STOPWORDS:
                tokens.append(segment)
            continue
        for index in range(len(segment) - 1):
            bigram = segment[index:index + 2]
            if bigram not in STOPWORDS:
                tokens.append(bigram)
    return tokens


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


class TfidfIndex:
    """在给定文档集合上建立 TF-IDF，并提供余弦相似度。"""

    def __init__(self, docs: list[list[str]]):
        self.docs = docs
        self.n = len(docs)
        self.df: Counter[str] = Counter()
        for tokens in docs:
            self.df.update(set(tokens))
        self.idf = {
            token: math.log((self.n + 1) / (count + 1)) + 1.0
            for token, count in self.df.items()
        }
        self.vectors = [self.vector(tokens) for tokens in docs]

    def vector(self, tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        vector = {
            token: (1.0 + math.log(count)) * self.idf.get(token, 1.0)
            for token, count in tf.items()
        }
        norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
        return {token: value / norm for token, value in vector.items()}

    @staticmethod
    def cosine(left: dict[str, float], right: dict[str, float]) -> float:
        if not left or not right:
            return 0.0
        if len(left) > len(right):
            left, right = right, left
        return sum(value * right.get(token, 0.0) for token, value in left.items())
