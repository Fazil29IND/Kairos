"""Environment loading, provider configuration, strict SSRF checks, and redaction."""
from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
VALID_PROVIDERS = {"openai_compat", "gemini", "anthropic"}
VALID_MODES = {"replay", "local", "api", "hybrid"}
KEY_RE = re.compile(r"^[A-Za-z0-9_]+$")


def load_env_map(root: Path = ROOT, environ: dict[str, str] | None = None) -> dict[str, str]:
    """Read `.env.local` then `.env` without shell evaluation or overriding os.environ."""
    base = dict(os.environ if environ is None else environ)
    loaded: dict[str, str] = {}
    for name in (".env.local", ".env"):
        path = root / name
        if not path.is_file():
            continue
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            if "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            if not KEY_RE.match(key) or key in base or key in loaded:
                continue
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            loaded[key] = val
    merged = dict(loaded)
    merged.update(base)
    return merged


def _get(env: dict[str, str], key: str) -> str | None:
    val = env.get(key)
    if val is None:
        return None
    stripped = val.strip()
    return stripped or None


def validate_url(raw: str, *, loopback_only: bool) -> str:
    """Strict SSRF guard: parse URL, forbid embedded credentials/queries/fragments."""
    cleaned = raw.strip()
    parsed = urlsplit(cleaned)
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Credentials in LLM URL are forbidden")
    if parsed.query or parsed.fragment:
        raise ValueError("Query/fragment in LLM base URL is forbidden")
    if not parsed.hostname:
        raise ValueError("LLM URL missing host")
    if loopback_only:
        if parsed.scheme != "http" or parsed.hostname not in LOOPBACK_HOSTS:
            raise ValueError(
                "LOCAL_LLM_BASE_URL must use http:// on loopback (127.0.0.1, localhost, or [::1])"
            )
    elif parsed.scheme != "https":
        raise ValueError("Cloud API base URL must use https://")
    return cleaned.rstrip("/")


@dataclass(frozen=True)
class ProviderConfig:
    id: str
    kind: str
    base_url: str
    model: str
    embed_model: str | None = None
    api_key: str | None = field(default=None, repr=False)
    loopback_only: bool = False

    def public_summary(self) -> dict[str, object]:
        return {
            "id": self.id,
            "provider": self.kind,
            "model": self.model,
            "embed_model": self.embed_model,
            "loopback": self.loopback_only,
            "configured": True,
            "has_key": bool(self.api_key),
        }


@dataclass(frozen=True)
class LlmConfig:
    root: Path
    default_mode: str
    allow_external_api: bool
    timeout_secs: int
    max_passages: int
    runs_per_model: int
    models_dir: Path
    l1_configured: bool
    l2: ProviderConfig | None
    api_primary: ProviderConfig | None
    api_secondary: ProviderConfig | None
    warnings: tuple[str, ...]
    _secrets: tuple[str, ...] = field(default=(), repr=False)

    def redact(self, text: str) -> str:
        out = text
        for secret in self._secrets:
            if secret:
                out = out.replace(secret, "[REDACTED]")
        return out


def _build_api(
    ident: str,
    kind_raw: str | None,
    base_raw: str | None,
    api_key: str | None,
    model: str | None,
    embed_model: str | None,
    warnings: list[str],
) -> ProviderConfig | None:
    if not api_key:
        return None
    if not model:
        warnings.append(f"{ident}: API key found but no model name set")
        return None
    kind = (kind_raw or "openai_compat").lower()
    defaults = {
        "openai_compat": "https://api.openai.com/v1",
        "gemini": "https://generativelanguage.googleapis.com",
        "anthropic": "https://api.anthropic.com",
    }
    if kind not in defaults:
        warnings.append(f"{ident}: unsupported provider '{kind}'")
        return None
    try:
        base_url = validate_url(base_raw or defaults[kind], loopback_only=False)
    except ValueError as exc:
        warnings.append(f"{ident}: {exc}")
        return None
    return ProviderConfig(
        id=ident,
        kind=kind,
        base_url=base_url,
        model=model,
        embed_model=embed_model,
        api_key=api_key,
        loopback_only=False,
    )


def _clamp_int(raw: str | None, default: int, lo: int, hi: int) -> int:
    try:
        val = int(raw) if raw is not None else default
    except ValueError:
        return default
    return max(lo, min(hi, val))


def load_config(root: Path = ROOT, environ: dict[str, str] | None = None) -> LlmConfig:
    env = load_env_map(root, environ)
    warnings: list[str] = []
    mode = (_get(env, "KAIROS_LLM_MODE") or "replay").lower()
    if mode not in VALID_MODES:
        warnings.append("Invalid KAIROS_LLM_MODE; defaulting to replay")
        mode = "replay"
    allow_external = _get(env, "KAIROS_ALLOW_EXTERNAL_API") == "1"
    timeout_secs = _clamp_int(_get(env, "KAIROS_LLM_TIMEOUT_SECS"), 45, 5, 120)
    max_passages = _clamp_int(_get(env, "KAIROS_LLM_MAX_PASSAGES"), 24, 1, 64)
    runs_per_model = _clamp_int(_get(env, "KAIROS_LLM_RUNS_PER_MODEL"), 1, 1, 3)

    models_raw = _get(env, "WS_MODELS")
    models_dir = (Path(models_raw) if Path(models_raw).is_absolute() else root / models_raw) if models_raw else root / "models"
    l1_configured = (
        (models_dir / "Qwen3-0.6B-Q4_0.gguf").is_file()
        and (models_dir / "smol" / "SmolLM2-360M-Instruct-Q4_K_M.gguf").is_file()
    )

    l2: ProviderConfig | None = None
    l2_url = _get(env, "LOCAL_LLM_BASE_URL")
    l2_model = _get(env, "LOCAL_LLM_MODEL")
    if l2_url and l2_model:
        try:
            clean = validate_url(l2_url, loopback_only=True)
            l2 = ProviderConfig(
                id="local-http",
                kind="openai_compat",
                base_url=clean,
                model=l2_model,
                embed_model=_get(env, "LOCAL_LLM_EMBED_MODEL"),
                api_key=_get(env, "LOCAL_LLM_API_KEY"),
                loopback_only=True,
            )
        except ValueError as exc:
            warnings.append(f"local-http: {exc}")
    elif l2_url and not l2_model:
        warnings.append("LOCAL_LLM_BASE_URL set without LOCAL_LLM_MODEL")

    if api_key := _get(env, "LLM_API_KEY"):
        p_kind, p_url, p_key = _get(env, "LLM_PROVIDER"), _get(env, "LLM_BASE_URL"), api_key
    elif api_key := _get(env, "OPENAI_API_KEY"):
        p_kind, p_url, p_key = "openai_compat", _get(env, "LLM_BASE_URL") or "https://api.openai.com/v1", api_key
    elif api_key := _get(env, "GEMINI_API_KEY"):
        p_kind, p_url, p_key = (
            "gemini",
            _get(env, "LLM_BASE_URL") or "https://generativelanguage.googleapis.com",
            api_key,
        )
    elif api_key := _get(env, "ANTHROPIC_API_KEY"):
        p_kind, p_url, p_key = "anthropic", _get(env, "LLM_BASE_URL") or "https://api.anthropic.com", api_key
    elif api_key := _get(env, "OPENROUTER_API_KEY"):
        p_kind, p_url, p_key = "openai_compat", _get(env, "LLM_BASE_URL") or "https://openrouter.ai/api/v1", api_key
    else:
        p_kind = p_url = p_key = None

    api_primary = _build_api(
        "api-primary", p_kind, p_url, p_key, _get(env, "LLM_MODEL"), _get(env, "LLM_EMBED_MODEL"), warnings
    )
    api_secondary = _build_api(
        "api-secondary",
        _get(env, "LLM_SECONDARY_PROVIDER"),
        _get(env, "LLM_SECONDARY_BASE_URL"),
        _get(env, "LLM_SECONDARY_API_KEY"),
        _get(env, "LLM_SECONDARY_MODEL"),
        None,
        warnings,
    )
    secrets = tuple(p.api_key for p in (l2, api_primary, api_secondary) if p and p.api_key)
    return LlmConfig(
        root=root,
        default_mode=mode,
        allow_external_api=allow_external,
        timeout_secs=timeout_secs,
        max_passages=max_passages,
        runs_per_model=runs_per_model,
        models_dir=models_dir,
        l1_configured=l1_configured,
        l2=l2,
        api_primary=api_primary,
        api_secondary=api_secondary,
        warnings=tuple(warnings),
        _secrets=secrets,
    )
