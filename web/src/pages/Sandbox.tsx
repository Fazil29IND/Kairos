import { useState } from 'react'
import { RotateCcw } from 'lucide-react'
import { Alert, Load, Next, Tabs, Tag, Title } from '../components/UI'
import {
    request,
    roles,
    useRequest,
    type Area,
    type Claim,
    type Evaluation,
    type LlmEvalResult,
    type LlmStatus,
    type Registry,
    type Role,
    type Rubric,
} from '../api/client'

type Choice = Role | 'unassigned'
const lines = [
    'Kitchens have extra meals while shelters need food.',
    'A volunteer reserves a pickup.',
    'Only one driver gets the job.',
]
const initial: Choice[] = ['problem', 'action', 'outcome']
type Options = {
    baseline: boolean
    replication: boolean
    limit: boolean
    exception: boolean
    unverified: boolean
    buzzword: boolean
}
const empty: Options = {
    baseline: false,
    replication: false,
    limit: false,
    exception: false,
    unverified: false,
    buzzword: false,
}
const labels = {
    baseline: 'Verified baseline',
    replication: 'Independent replication',
    limit: 'Declared limit',
    exception: 'Demonstrated exception',
    unverified: 'Unverified scale claim',
    buzzword: 'Unsupported AI wording in P2',
}

function scenario(area: Area, selected: Choice[], flags: Options, relation: string) {
    const evidence: Registry = {},
        claims: Claim[] = [],
        verified: Record<string, string> = {},
        readings: Record<string, Record<string, number>> = {}
    function add(id: string, kind: string, where: string, text: string, choice?: Choice) {
        evidence[id] = { kind, where, text }
        if (choice)
            readings[id] = Object.fromEntries(roles.map((role) => [role, Number(role === choice)]))
    }
    lines.forEach((s, i) =>
        add(
            'P' + (i + 1),
            'slide',
            'slide:1:L' + (i + 1),
            i === 1 && flags.buzzword ? s + ' AI enabled.' : s,
            selected[i],
        ),
    )
    add('D1', 'demo', 'demo:L1', 'The first reservation succeeded. A second attempt failed.')
    const checks: Record<string, string> = {
        D1: relation === 'conflicting' ? 'supports' : relation,
    }
    if (relation === 'conflicting') {
        add('D3', 'demo', 'demo:L3', 'A second reservation succeeded.')
        checks.D3 = 'contradicts'
    }
    claims.push({ source: 'P3', quote: lines[2], checks })
    if (flags.unverified) {
        add('P4', 'slide', 'slide:2:L1', 'We support one million simultaneous requests.', 'outcome')
        claims.push({ source: 'P4', quote: evidence.P4.text, checks: {} })
    }
    if (flags.limit) {
        add('P5', 'slide', 'slide:2:L2', 'Only one site participated.', 'problem')
        verified.limit = 'P5'
    }
    if (area === 'idea' && flags.baseline) {
        add('P6', 'slide', 'slide:2:L3', 'Dispatch is faster than manual calls.', 'action')
        add('X1', 'test', 'trial:1', 'The timed run beat manual dispatch.')
        claims.push({ source: 'P6', quote: evidence.P6.text, checks: { X1: 'supports' } })
        verified.baseline = 'X1'
        if (flags.replication) {
            add('X2', 'test', 'trial:2', 'Another site repeated the result.')
            verified.replication = 'X2'
        }
    }
    if (area === 'pitch' && flags.exception) {
        add('P7', 'slide', 'slide:2:L4', 'Expired jobs cannot be claimed.', 'action')
        add('D2', 'demo', 'demo:L2', 'The expired job was rejected.')
        claims.push({ source: 'P7', quote: evidence.P7.text, checks: { D2: 'supports' } })
        verified.exception = 'D2'
    }
    return { area, evidence, claims, verified, readings }
}
type ReaderTab = 'Deterministic' | 'Local LLM' | 'API LLM' | 'Hybrid'
const readerTabs: ReaderTab[] = ['Deterministic', 'Local LLM', 'API LLM', 'Hybrid']

function LiveReaderPanel({ input }: { input: ReturnType<typeof scenario> }) {
    const [tab, setTab] = useState<ReaderTab>('Deterministic')
    const [localEngine, setLocalEngine] = useState<'l1' | 'l2'>('l2')
    const [method, setMethod] = useState<'structured' | 'embedding'>('structured')
    const [busy, setBusy] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const [result, setResult] = useState<LlmEvalResult | null>(null)
    const { data: status } = useRequest<LlmStatus>('llm/status')

    const mode =
        tab === 'Local LLM'
            ? 'local'
            : tab === 'API LLM'
              ? 'api'
              : tab === 'Hybrid'
                ? 'hybrid'
                : 'replay'
    const l1Ok = Boolean(status?.local.l1_gguf.configured)
    const l2Ok = Boolean(status?.local.l2_http.configured)
    const apiOk = Boolean(status?.api.primary.configured)
    const extOk = Boolean(status?.allow_external_api)
    const localOk = localEngine === 'l1' ? l1Ok : l2Ok
    const canRun =
        mode === 'local'
            ? localOk
            : mode === 'api'
              ? apiOk && extOk
              : mode === 'hybrid'
                ? localOk && apiOk && extOk
                : false

    async function runLive() {
        if (mode === 'replay') return
        setBusy(true)
        setError(null)
        setResult(null)
        try {
            const out = await request<LlmEvalResult>('llm/evaluate', {
                mode,
                ...(mode === 'local' || mode === 'hybrid' ? { local_engine: localEngine } : {}),
                ...(mode !== 'local' || localEngine === 'l2' ? { method } : {}),
                evaluation: input,
            })
            setResult(out)
        } catch (e) {
            setError((e as Error).message)
        } finally {
            setBusy(false)
        }
    }

    return (
        <section className="card stack">
            <div className="row">
                <h2>Reader backend</h2>
                <Tag warn={mode !== 'replay'}>
                    {mode === 'replay' ? 'Deterministic · Local' : 'HOLD · Advisory only'}
                </Tag>
            </div>
            <Tabs
                label="Reader mode"
                items={readerTabs}
                value={tab}
                onChange={(next) => {
                    setTab(next)
                    setError(null)
                    setResult(null)
                }}
            />
            {mode === 'replay' ? (
                <p className="hint">
                    Runs entirely locally using your assigned role sliders and pure Rust rubric
                    rules. Zero network calls and zero API keys required.
                </p>
            ) : (
                <div className="stack">
                    {(mode === 'api' || mode === 'hybrid') && (
                        <Alert>
                            External API mode sends clean, non-quarantined passages to your
                            configured provider from this localhost server. API keys stay
                            server-side in <code>.env.local</code>. Synthetic or approved inputs
                            only.
                        </Alert>
                    )}
                    <div className="flex flex-wrap gap-3 items-center">
                        {(mode === 'local' || mode === 'hybrid') && (
                            <label className="flex items-center gap-2">
                                Local engine
                                <select
                                    value={localEngine}
                                    onChange={(e) => setLocalEngine(e.target.value as 'l1' | 'l2')}
                                >
                                    <option value="l2">
                                        L2 HTTP (Ollama / LM Studio){l2Ok ? '' : ' — unconfigured'}
                                    </option>
                                    <option value="l1">
                                        L1 GGUF (Qwen3 + SmolLM2){l1Ok ? '' : ' — unconfigured'}
                                    </option>
                                </select>
                            </label>
                        )}
                        {(mode !== 'local' || localEngine === 'l2') && (
                            <label className="flex items-center gap-2">
                                Method
                                <select
                                    value={method}
                                    onChange={(e) =>
                                        setMethod(e.target.value as 'structured' | 'embedding')
                                    }
                                >
                                    <option value="structured">Structured role JSON</option>
                                    <option value="embedding">Embedding centroid cosine</option>
                                </select>
                            </label>
                        )}
                        <button
                            className="btn primary"
                            disabled={!canRun || busy}
                            onClick={runLive}
                        >
                            {busy ? 'Running…' : 'Run live evaluation'}
                        </button>
                    </div>
                    {!canRun && status && (
                        <p className="hint">
                            Configure <code>.env.local</code> (copy from <code>.env.example</code>)
                            and restart the localhost server.{' '}
                            {(mode === 'api' || mode === 'hybrid') && !extOk
                                ? 'Set KAIROS_ALLOW_EXTERNAL_API=1 to enable cloud API calls.'
                                : ''}
                        </p>
                    )}
                    {error && <Alert>{error}</Alert>}
                    {result && (
                        <div className="inset stack">
                            <div className="flex gap-2 flex-wrap">
                                <Tag warn>
                                    {result.quarantined
                                        ? 'Quarantined before LLM call'
                                        : 'api_parity = ' + String(Boolean(result.api_parity))}
                                </Tag>
                                {result.model_gap !== undefined && result.model_gap !== null && (
                                    <Tag warn={result.model_gap > 0}>
                                        Model gap · {result.model_gap}
                                    </Tag>
                                )}
                                {result.flags.map((f) => (
                                    <Tag key={f} warn>
                                        {f.replaceAll('_', ' ')}
                                    </Tag>
                                ))}
                            </div>
                            {result.models.map((m) => (
                                <div key={m.id} className="item stack">
                                    <div className="row">
                                        <b>
                                            {m.backend} · {m.provider} · {m.model}
                                        </b>
                                        <Tag warn={!m.api_parity}>
                                            {m.result.score === null
                                                ? 'Abstain'
                                                : m.result.score + ' / 5'}
                                        </Tag>
                                    </div>
                                    <p className="hint">
                                        {m.method} · {m.result.justification}
                                    </p>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}
        </section>
    )
}

export default function Sandbox({ go }: { go: (i: number) => void }) {
    const [area, setArea] = useState<Area>('idea')
    const [selected, select] = useState(initial)
    const [flags, setFlags] = useState(empty)
    const [relation, setRelation] = useState('supports')
    function reset() {
        select(initial)
        setFlags(empty)
        setRelation('supports')
    }
    const input = scenario(area, selected, flags, relation)
    return (
        <>
            <Title label="Scoring sandbox · WS7" title="What earns a score?">
                Assign roles to an illustrative submission. Rust applies the candidate rubric to
                your selections. These examples are separate from the archived pilot.
            </Title>
            <div className="row">
                <Tabs
                    label="Criterion"
                    items={['idea', 'pitch'] as const}
                    value={area}
                    onChange={setArea}
                />
                <button className="btn" onClick={reset}>
                    <RotateCcw />
                    Reset
                </button>
            </div>
            <LiveReaderPanel input={input} />
            <div className="two">
                <section className="card stack">
                    <h2>Passage roles</h2>
                    {lines.map((_, i) => (
                        <label className="role-field" key={i}>
                            <span>
                                <code>P{i + 1}</code> {input.evidence['P' + (i + 1)].text}
                            </span>
                            <select
                                aria-label={'P' + (i + 1) + ' role'}
                                value={selected[i]}
                                onChange={(e) =>
                                    select(
                                        selected.map((r, j) =>
                                            j === i ? (e.target.value as Choice) : r,
                                        ),
                                    )
                                }
                            >
                                {[...roles, 'unassigned'].map((r) => (
                                    <option key={r}>{r}</option>
                                ))}
                            </select>
                        </label>
                    ))}
                    <label>
                        Independent check for P3
                        <select value={relation} onChange={(e) => setRelation(e.target.value)}>
                            {['supports', 'inconclusive', 'contradicts', 'conflicting'].map((r) => (
                                <option key={r}>{r}</option>
                            ))}
                        </select>
                    </label>
                    <h3>Additional evidence</h3>
                    {(Object.keys(labels) as (keyof Options)[])
                        .filter((k) =>
                            area === 'pitch'
                                ? !['baseline', 'replication'].includes(k)
                                : k !== 'exception',
                        )
                        .map((k) => (
                            <label className="flex gap-3 items-center" key={k}>
                                <input
                                    type="checkbox"
                                    checked={flags[k]}
                                    disabled={k === 'replication' && !flags.baseline}
                                    onChange={(e) =>
                                        setFlags({
                                            ...flags,
                                            [k]: e.target.checked,
                                            ...(k === 'baseline' && !e.target.checked
                                                ? { replication: false }
                                                : {}),
                                        })
                                    }
                                />
                                {labels[k]}
                            </label>
                        ))}
                </section>
                <div className="stack">
                    <div aria-live="polite">
                        <Load<Evaluation> path="sandbox/evaluate" body={input}>
                            {(r) => (
                                <section className="card stack">
                                    <div className="row">
                                        <h2>Advisory {area}</h2>
                                        <Tag warn>HOLD</Tag>
                                    </div>
                                    <div className="value">
                                        {r.score === null ? 'Abstain' : r.score + ' / 5'}
                                    </div>
                                    <p>{r.justification}</p>
                                    <div className="flex gap-2 flex-wrap">
                                        {r.flags.map((f) => (
                                            <Tag key={f} warn>
                                                {f.replaceAll('_', ' ')}
                                            </Tag>
                                        ))}
                                    </div>
                                    <div className="inset">
                                        <code>eligible_score = null</code>
                                        <p className="hint">
                                            Synthetic evidence, pending policy and missing human
                                            calibration keep every result advisory.
                                        </p>
                                    </div>
                                    {r.citations.length > 0 && (
                                        <details open>
                                            <summary>Cited evidence</summary>
                                            {r.citations.map((id) => (
                                                <p key={id}>
                                                    <code>
                                                        {id} ·{' '}
                                                        {Object.keys(r.basis)
                                                            .filter((k) => r.basis[k] === id)
                                                            .join(', ')}
                                                    </code>{' '}
                                                    {input.evidence[id].text}
                                                </p>
                                            ))}
                                        </details>
                                    )}
                                    {r.coverage && (
                                        <div className="stack">
                                            <h3>Claim checks</h3>
                                            {r.coverage.checked.map((c) => (
                                                <div key={c.source} className="row">
                                                    <code>{c.source}</code>
                                                    <Tag warn={c.review}>{c.status}</Tag>
                                                </div>
                                            ))}
                                            <p className="hint">
                                                {r.coverage.unlinked_spans.length} unlinked spans ·{' '}
                                                {r.auxiliary?.length} auxiliary passages excluded
                                                from core roles
                                            </p>
                                        </div>
                                    )}
                                </section>
                            )}
                        </Load>
                    </div>
                    <Load<Rubric> path="rubric">
                        {(rubric) => (
                            <details className="card">
                                <summary>Candidate {area} anchors</summary>
                                {rubric[area].map(([text, example], i) => (
                                    <div className="item" key={i}>
                                        <b>
                                            {i + 1}. {text}
                                        </b>
                                        <p>{example}</p>
                                    </div>
                                ))}
                            </details>
                        )}
                    </Load>
                </div>
            </div>
            <Next go={go} to={4}>
                Test the safeguards
            </Next>
        </>
    )
}
