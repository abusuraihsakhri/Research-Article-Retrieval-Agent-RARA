from .base import (
    PublisherAdapter, ElsevierAdapter, SpringerNatureAdapter, WileyAdapter,
    TaylorFrancisAdapter, OxfordAdapter, BMJAdapter, SageAdapter,
)

class PublisherRegistry:
    def __init__(self):
        self.adapters = [
            ElsevierAdapter(), SpringerNatureAdapter(), WileyAdapter(),
            TaylorFrancisAdapter(), OxfordAdapter(), BMJAdapter(), SageAdapter(),
        ]
        self.generic = PublisherAdapter()

    def get(self, url: str = "", publisher: str = "") -> PublisherAdapter:
        for adapter in self.adapters:
            if adapter.matches(url, publisher):
                return adapter
        return self.generic

    def names(self):
        return [a.name for a in self.adapters]
