import random
from urllib.parse import urlparse
from .config import EXPLORATION_RATE
from .database import Database

DEFAULT_METHODS = [
    "oa_direct",
    "publisher_browser",
]

class StrategyLearner:
    def __init__(self, db: Database):
        self.db = db

    def domain(self, url: str) -> str:
        return urlparse(url).netloc.lower()

    def rank(self, domain: str, methods=None):
        methods = methods or DEFAULT_METHODS
        rows = {
            method: (success, failure)
            for _, method, success, failure, _, _ in self.db.strategy_rows(domain)
        }

        scored = []
        for method in methods:
            success, failure = rows.get(method, (0, 0))
            total = success + failure

            # Beta-smoothed empirical success rate.
            rate = (success + 1) / (total + 2)

            # Small exploration bonus for untried methods.
            if total == 0:
                rate += 0.10

            scored.append((rate, method))

        # Occasionally explore a lower-ranked strategy.
        scored.sort(reverse=True)
        if len(scored) > 1 and random.random() < EXPLORATION_RATE:
            random.shuffle(scored)

        return [method for _, method in scored]

    def record(self, domain: str, method: str, success: bool):
        self.db.update_strategy(domain, method, success)
