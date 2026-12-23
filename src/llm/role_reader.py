"""Per-passage structured-role and embedding-role readers (no digit generation)."""
from __future__ import annotations

import math
import urllib.request

from engine.reader import EXAMPLES, ROLES

from .config import LlmConfig, ProviderConfig
from .providers import call_chat, call_embed


def _unit(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if not math.isfinite(norm) or norm <= 0.0:
        raise ValueError("Zero or non-finite embedding vector")
    return [x / norm for x in vec]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class StructuredRoleReader:
    """Universal chat-API role classifier using strict JSON affinity vectors."""

    method = "structured-role"

    def __init__(
        self,
        cfg: LlmConfig,
        provider: ProviderConfig,
        opener: urllib.request.OpenerDirector | None = None,
    ) -> None:
        self.cfg = cfg
        self.provider = provider
        self.opener = opener

    def read_passages(self, area: str, passages: dict[str, str]) -> dict[str, dict[str, float]]:
        if len(passages) > self.cfg.max_passages:
            raise ValueError(f"Too many primary passages ({len(passages)} > max {self.cfg.max_passages})")
        return {
            key: call_chat(self.cfg, self.provider, area, passages[key], self.opener)
            for key in sorted(passages)
        }


class EmbeddingRoleReader:
    """Centered cosine similarity over the fixed Tier 1 EXAMPLES bank."""

    method = "embedding-role"

    def __init__(
        self,
        cfg: LlmConfig,
        provider: ProviderConfig,
        opener: urllib.request.OpenerDirector | None = None,
    ) -> None:
        self.cfg = cfg
        self.provider = provider
        self.opener = opener
        self._centroids: tuple[list[float], dict[str, list[float]]] | None = None

    def _prepare(self) -> tuple[list[float], dict[str, list[float]]]:
        if self._centroids is not None:
            return self._centroids
        by_role: dict[str, list[list[float]]] = {
            role: [call_embed(self.cfg, self.provider, text, self.opener) for text in EXAMPLES[role]]
            for role in ROLES
        }
        all_vecs = [v for role in ROLES for v in by_role[role]]
        dim = len(all_vecs[0])
        if dim == 0 or any(len(v) != dim for v in all_vecs):
            raise ValueError("Inconsistent embedding dimensions")
        center = [sum(v[i] for v in all_vecs) / len(all_vecs) for i in range(dim)]
        centroids: dict[str, list[float]] = {}
        for role in ROLES:
            normed = [_unit([v[i] - center[i] for i in range(dim)]) for v in by_role[role]]
            centroids[role] = _unit([sum(u[i] for u in normed) / len(normed) for i in range(dim)])
        self._centroids = (center, centroids)
        return self._centroids

    def read_passages(self, area: str, passages: dict[str, str]) -> dict[str, dict[str, float]]:
        del area
        if len(passages) > self.cfg.max_passages:
            raise ValueError(f"Too many primary passages ({len(passages)} > max {self.cfg.max_passages})")
        center, centroids = self._prepare()
        out: dict[str, dict[str, float]] = {}
        for key in sorted(passages):
            raw = call_embed(self.cfg, self.provider, passages[key], self.opener)
            centered = _unit([raw[i] - center[i] for i in range(len(center))])
            out[key] = {
                role: round(max(-1.0, min(1.0, _dot(centroids[role], centered))), 7)
                for role in ROLES
            }
        return out
