from collections import defaultdict
import re

import sqlparse
from sqlparse.tokens import Name

from .pgliterals.main import get_literals

sqlparse.engine.grouping.MAX_GROUPING_DEPTH = None  # type: ignore[assignment]
sqlparse.engine.grouping.MAX_GROUPING_TOKENS = None  # type: ignore[assignment]

white_space_regex = re.compile("\\s+", re.MULTILINE)


def _compile_regex(keyword: str) -> re.Pattern[str]:
    # Surround the keyword with word boundaries and replace interior whitespace
    # with whitespace wildcards
    pattern = "\\b" + white_space_regex.sub(r"\\s+", keyword) + "\\b"
    return re.compile(pattern, re.MULTILINE | re.IGNORECASE)


keywords = get_literals("keywords")
keyword_regexs = {kw: _compile_regex(kw) for kw in keywords}
word_regex = re.compile(r"\w+")
phrase_regexs = {kw: regex for kw, regex in keyword_regexs.items() if not word_regex.fullmatch(kw)}


class PrevalenceCounter:
    def __init__(self) -> None:
        self.keyword_counts: defaultdict[str, int] = defaultdict(int)
        self.name_counts: defaultdict[str, int] = defaultdict(int)

    def update(self, text: str) -> None:
        self.update_keywords(text)
        self.update_names(text)

    def update_names(self, text: str) -> None:
        for parsed in sqlparse.parse(text):
            for token in parsed.flatten():
                if token.ttype in Name:
                    self.name_counts[token.value] += 1

    def clear_names(self) -> None:
        self.name_counts = defaultdict(int)

    def update_keywords(self, text: str) -> None:
        # Uppercasing is equivalent to re.IGNORECASE only for ASCII input.
        patterns = keyword_regexs
        if text.isascii():
            for match in word_regex.finditer(text):
                keyword = match[0].upper()
                if keyword in keyword_regexs:
                    self.keyword_counts[keyword] += 1
            # Match phrases separately so overlapping keywords all count.
            patterns = phrase_regexs

        for keyword, regex in patterns.items():
            for _ in regex.finditer(text):
                self.keyword_counts[keyword] += 1

    def keyword_count(self, keyword: str) -> int:
        return self.keyword_counts[keyword]

    def name_count(self, name: str) -> int:
        return self.name_counts[name]
