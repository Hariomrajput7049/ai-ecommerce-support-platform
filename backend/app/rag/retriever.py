import math
import os
import re
from typing import List, Dict, Any, Optional
from backend.app.core.config import settings
from backend.app.core.logging_config import logger


class PolicySection:
    def __init__(self, title: str, content: str):
        self.title = title.strip()
        self.content = content.strip()
        self.full_text = f"{self.title}\n{self.content}"
        self.tokens = self._tokenize(self.full_text)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        # Lowercase and split on non-alphanumeric characters
        return [w.lower() for w in re.findall(r"\w+", text) if len(w) > 1]


class PolicyRetriever:
    """
    Keyword and BM25 document retriever over docs/return_policy.md.
    Provides fast, deterministic, inspectable retrieval without external search APIs.
    """
    def __init__(self, policy_path: Optional[str] = None):
        self.policy_path = policy_path or settings.POLICY_FILE_PATH
        self.sections: List[PolicySection] = []
        self.avg_doc_len: float = 0.0
        self.doc_count: int = 0
        self.doc_freqs: Dict[str, int] = {}
        self.k1 = 1.5
        self.b = 0.75
        self._load_and_index()

    def _resolve_path(self) -> str:
        if os.path.exists(self.policy_path):
            return self.policy_path
        # Alternative path
        alt_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "docs", "return_policy.md")
        if os.path.exists(alt_path):
            return alt_path
        return self.policy_path

    def _load_and_index(self):
        resolved_path = self._resolve_path()
        if not os.path.exists(resolved_path):
            logger.warning(f"Policy file not found at {resolved_path}")
            return

        with open(resolved_path, "r", encoding="utf-8") as f:
            raw_text = f.read()

        # Split into sections based on ## or ###
        raw_sections = re.split(r"\n(?=#{2,3}\s+)", raw_text)
        self.sections = []

        for sec in raw_sections:
            sec = sec.strip()
            if not sec:
                continue
            lines = sec.split("\n", 1)
            title = re.sub(r"^#{1,4}\s*", "", lines[0])
            content = lines[1] if len(lines) > 1 else ""
            self.sections.append(PolicySection(title=title, content=content))

        self.doc_count = len(self.sections)
        if self.doc_count == 0:
            return

        total_tokens = sum(len(s.tokens) for s in self.sections)
        self.avg_doc_len = total_tokens / self.doc_count

        # Compute document frequency for each term
        self.doc_freqs = {}
        for sec in self.sections:
            unique_terms = set(sec.tokens)
            for t in unique_terms:
                self.doc_freqs[t] = self.doc_freqs.get(t, 0) + 1

    def retrieve(self, query: str, top_k: int = 2) -> List[Dict[str, Any]]:
        """
        Rank sections using BM25 relevance score.
        """
        if not self.sections:
            self._load_and_index()

        query_tokens = [w.lower() for w in re.findall(r"\w+", query) if len(w) > 1]
        if not query_tokens:
            return []

        scores = []
        for sec in self.sections:
            score = 0.0
            doc_len = len(sec.tokens)
            term_counts = {}
            for t in sec.tokens:
                term_counts[t] = term_counts.get(t, 0) + 1

            for qt in query_tokens:
                if qt not in term_counts:
                    continue
                tf = term_counts[qt]
                df = self.doc_freqs.get(qt, 0)
                # BM25 IDF with smoothing
                idf = math.log((self.doc_count - df + 0.5) / (df + 0.5) + 1.0)
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / (self.avg_doc_len or 1.0)))
                score += idf * (numerator / denominator)

            scores.append((score, sec))

        # Sort descending by score
        scores.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, sec in scores[:top_k]:
            if score > 0.01:
                results.append({
                    "title": sec.title,
                    "content": sec.content,
                    "score": round(score, 4)
                })

        return results


retriever = PolicyRetriever()
