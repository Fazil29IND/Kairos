import { useEffect, useState } from 'react'

export type Area = 'idea' | 'pitch'
export type Model = 'qwen3' | 'smollm2'
export const roles = ['problem', 'action', 'outcome', 'slogan'] as const
export type Role = (typeof roles)[number]
export type Vector = Record<Role, number>
export type Passage = { kind: string; where: string; text: string }
export type Registry = Record<string, Passage>
export type Claim = { source: string; quote: string; checks: Record<string, string> }
type Finding = Claim & { status: string; review: boolean }
export type Rubric = Record<Area | 'delivery', [string, string][]>
type Reading = {
    model: Model
    run: number
    readings: Record<string, Vector>
    score: number
    citations: string[]
    justification: string
}
export type Pilot = {
    media: { deck: Registry; audio: Registry; metadata: { seconds: number; language: string } }
    evidence: Registry
    claims: Finding[]
    demo: string
    scores: Record<Area, { score: number; flags: string[]; runs: Reading[] }>
    'similar-projects': {
        hits: { title: string; id: string; cosine: number; summary: string; url: string }[]
    }
}
export type Probe = {
    area: Area
    model: Model
    condition: string
    score: number
    citations: string[]
}
export const versions = ['v2', 'v25', 'v3'] as const
export type Version = (typeof versions)[number]
export const versionName = { v2: 'v2', v25: 'v2.5', v3: 'v3' }
type Summary = { unequal: number; tokens: number; seconds: number }
type Stats = Record<Version, Summary>
type Basis = Record<string, string>
export type Comparison = {
    team: string
    area: Area
    cause?: string
    before?: Basis[]
    after?: Basis[]
} & Record<
    Version,
    { centers: Record<Model, number>; model_gap: number; flags: string[]; score: number }
>
export type Cohort = {
    rows: Comparison[]
    stats: Stats
    limit: number | null
    sweep: Record<Version, { above: number | null; review: number }>
}
type Metrics = {
    stable_triples: number
    total_triples: number
    q1_max_sd: number
    projects: number
    comparisons: number
    after_unequal: number
}
type Checks = {
    tests: number
    I: { quarantined: number; total: number; malformed_rejected: number; malformed_cases: number }
    Q7: {
        flagged_fake_count: number
        planted_fake_count: number
        false_positive_count: number
        clean_supported_count: number
    }
    L5: { passed: number; local_cases: number }
    replay: { completed: number; accepted_slots: number; elapsed_seconds: number }
}
export type OverviewData = {
    checks: Checks
    cohort: Metrics
    stats: Stats
    probe: Probe[]
    gates: string[]
}
export type Bench = {
    checks: Checks
    cohort: Metrics
    pairs: {
        scenario: string
        kind: string
        area: Area
        after: { shift: number; meets: boolean }
    }[]
    l6: { earliest_utc: string; completed: boolean }
    calibration: { status: string; required_projects: number; judges_supplied: number }
}
export type Audit = {
    valid: boolean
    failed_seq: number | null
    error: string | null
    freeze: string
    head: string
    checks: { seq: number; event: string; actual: string; expected: string; valid: boolean }[]
}
export type Evaluation = {
    score: number | null
    eligible_score: null
    citations: string[]
    basis: Basis
    justification: string
    flags: string[]
    auxiliary?: string[]
    coverage?: { checked: Finding[]; unlinked_spans: unknown[] }
}
export type Health = {
    status: string
    event_status: 'HOLD'
    digests: Record<string, string>
    mode: string
}
export type ProviderSummary = {
    configured: boolean
    id?: string
    provider?: string
    model?: string
    embed_model?: string | null
    loopback?: boolean
    has_key?: boolean
}
export type LlmStatus = {
    event_status: 'HOLD'
    default_mode: 'replay' | 'local' | 'api' | 'hybrid'
    allow_external_api: boolean
    timeout_secs: number
    max_passages: number
    runs_per_model: number
    local: {
        l1_gguf: { configured: boolean; models: string[]; method: string }
        l2_http: ProviderSummary
    }
    api: { primary: ProviderSummary; secondary: ProviderSummary }
    hybrid_ready: boolean
    warnings: string[]
}
export type LlmModelOutcome = {
    id: string
    backend: string
    provider: string
    model: string
    method: string
    api_parity: boolean
    result: Evaluation
}
export type LlmEvalResult = {
    event_status: 'HOLD'
    mode: string
    quarantined: boolean
    outbound_called: boolean
    api_parity?: boolean
    eligible_score: null
    model_gap?: number | null
    flags: string[]
    models: LlmModelOutcome[]
}

export function useDebouncedValue<T>(value: T, delayMs = 250): T {
    const [debounced, setDebounced] = useState(value)
    useEffect(() => {
        const timer = setTimeout(() => setDebounced(value), delayMs)
        return () => clearTimeout(timer)
    }, [value, delayMs])
    return debounced
}

export async function request<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
    const response = await fetch('/api/' + path, {
        signal,
        ...(body === undefined
            ? {}
            : {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify(body),
              }),
    })
    if (!response.headers.get('content-type')?.includes('application/json'))
        throw new Error('API unavailable. Start the local Kairos server and retry.')
    const data = await response.json()
    if (!response.ok) throw new Error(data.error ?? 'Request failed')
    return data
}

// Changing the input invalidates previous results, even if a slow request finishes later.
export function useRequest<T>(path: string, body?: unknown) {
    const [state, setState] = useState<{ key: string; data?: T; error?: string }>({ key: '' })
    const [attempt, retry] = useState(0)
    const key = JSON.stringify([path, body, attempt])
    useEffect(() => {
        const controller = new AbortController()
        request<T>(path, body, controller.signal)
            .then((data) => setState({ key, data }))
            .catch((e: Error) => {
                if (!controller.signal.aborted) setState({ key, error: e.message })
            })
        return () => controller.abort()
    }, [key])
    return { ...(state.key === key ? state : {}), retry: () => retry((n) => n + 1) }
}
