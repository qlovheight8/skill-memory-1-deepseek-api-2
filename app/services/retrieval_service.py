import re

from app.database.models.retrieval import RetrievalDocument
from app.database.repositories.retrieval import RetrievalRepository


class SimilarDocument:
    def __init__(self, document: RetrievalDocument, score: float) -> None:
        self.document = document
        self.score = score


class LocalSemanticRetriever:
    def __init__(self, repository: RetrievalRepository) -> None:
        self._repository = repository

    def search(self, query: str, limit: int = 5) -> list[SimilarDocument]:
        query_tokens = self._tokens(query)
        scored: list[SimilarDocument] = []
        for document in self._repository.documents():
            doc_tokens = self._tokens(" ".join([document.title, document.text, *document.tags]))
            score = self._jaccard(query_tokens, doc_tokens)
            if score > 0:
                scored.append(SimilarDocument(document=document, score=round(score, 4)))
        return sorted(scored, key=lambda item: item.score, reverse=True)[:limit]

    def _tokens(self, text: str) -> set[str]:
        latin = set(re.findall(r"[a-zA-Z0-9]+", text.lower()))
        cjk = {char for char in text if "\u4e00" <= char <= "\u9fff"}
        return latin | cjk

    def _jaccard(self, left: set[str], right: set[str]) -> float:
        if not left or not right:
            return 0.0
        return len(left & right) / len(left | right)

