import { useState, type FormEvent } from 'react'
import { Download, LockKeyhole } from 'lucide-react'
import { Alert, Load, Next, Tabs, Tag, Title } from '../components/UI'
import {
    request,
    useDebouncedValue,
    type Pilot,
    type Rubric,
} from '../api/client'

type Locked = {
    team: string
    judge: string
    pitch: number
    delivery: number
    timestamp: string
    justification: string
}
function Rating({ area, rubric }: { area: 'pitch' | 'delivery'; rubric: Rubric }) {
    const [level, set] = useState<number>()
    return (
        <fieldset className="stack">
            <legend className="capitalize">
                {area === 'pitch' ? 'Pitch content' : 'Live delivery'}
            </legend>
            <div className="rating">
                {rubric[area].map(([text], i) => (
                    <label key={i}>
                        <input
                            name={area}
                            type="radio"
                            required
                            value={i + 1}
                            aria-label={area + ' ' + (i + 1) + '. ' + text}
                            onChange={() => set(i)}
                        />
                        <span>{i + 1}</span>
                    </label>
                ))}
            </div>
            <p className="hint">
                {level === undefined ? 'Select a proposed level.' : rubric[area][level].join(' ')}
            </p>
            <details>
                <summary>All five anchors</summary>
                {rubric[area].map(([text, example], i) => (
                    <p key={i}>
                        <b>
                            {i + 1}. {text}
                        </b>{' '}
                        {example}
                    </p>
                ))}
            </details>
        </fieldset>
    )
}
function Scorecard({ rubric }: { rubric: Rubric }) {
    const [locked, lock] = useState<Locked>()
    const [error, fail] = useState('')
    function submit(e: FormEvent<HTMLFormElement>) {
        e.preventDefault()
        const val = new FormData(e.currentTarget)
        const read = (key: string) => String(val.get(key)).trim()
        if (!read('justification')) {
            fail('Enter an observation before locking.')
            return
        }
        fail('')
        lock({
            team: read('team'),
            judge: read('judge'),
            timestamp: read('timestamp'),
            justification: read('justification'),
            pitch: Number(read('pitch')),
            delivery: Number(read('delivery')),
        })
    }
    return (
        <div className="two">
            <form onSubmit={submit} className="card stack">
                <div className="row">
                    <h2>Independent observation</h2>
                    <Tag>{locked ? 'Locked' : 'Blind'}</Tag>
                </div>
                <p>
                    Use synthetic observations only. Rate delivery yourself, ignoring accent, polish
                    and speaking style.
                </p>
                <fieldset className="stack disabled:opacity-70" disabled={!!locked}>
                    <div className="flex gap-3">
                        <label>
                            Team
                            <input
                                required
                                name="team"
                                placeholder="Team #001"
                                pattern="Team #[0-9]{3}"
                                title="Team #NNN"
                            />
                        </label>
                        <label>
                            Judge
                            <input
                                required
                                name="judge"
                                placeholder="J001"
                                pattern="J[0-9]{3}"
                                title="JNNN"
                            />
                        </label>
                    </div>
                    <Rating area="pitch" rubric={rubric} />
                    <Rating area="delivery" rubric={rubric} />
                    <label>
                        Observation time
                        <input
                            name="timestamp"
                            required
                            placeholder="MM:SS"
                            pattern="[0-9]{2}:[0-5][0-9]"
                            title="MM:SS"
                        />
                    </label>
                    <label>
                        Evidence observed
                        <textarea name="justification" required maxLength={2000} />
                    </label>
                    {!locked && (
                        <button className="btn primary">
                            <LockKeyhole />
                            Lock independent ratings
                        </button>
                    )}
                </fieldset>
                {error && <Alert>{error}</Alert>}
            </form>
            {locked ? (
                <Comparison locked={locked} edit={() => lock(undefined)} />
            ) : (
                <section className="card stack">
                    <LockKeyhole />
                    <h2>Comparison hidden</h2>
                    <p>
                        Lock both ratings and a timestamped observation before comparing your pitch
                        rating with the advisory reading. No AI rating exists for delivery.
                    </p>
                </section>
            )}
        </div>
    )
}
function Comparison({ locked, edit }: { locked: Locked; edit: () => void }) {
    const [ai, setAI] = useState(''),
        [limit, setLimit] = useState(''),
        [reason, explain] = useState('')
    const [error, fail] = useState(''),
        [valid, accept] = useState(false),
        [busy, wait] = useState(false)
    const gap = ai !== '' ? Math.abs(Number(ai) - locked.pitch) : null
    const required = gap !== null && limit !== '' && gap > Number(limit)
    const record = { ...locked, reason: reason.trim() }
    async function validate(e: FormEvent<HTMLFormElement>) {
        e.preventDefault()
        wait(true)
        fail('')
        try {
            const result = await request<{ valid: boolean }>('judge/validate', {
                record,
                ai_pitch: Number(ai),
                gap_limit: Number(limit),
            })
            accept(result.valid)
        } catch (e) {
            fail((e as Error).message)
        } finally {
            wait(false)
        }
    }
    function save() {
        const link = document.createElement('a')
        link.href = URL.createObjectURL(
            new Blob([JSON.stringify(record, null, 2)], { type: 'application/json' }),
        )
        link.download = 'demo-' + locked.team.slice(-3) + '-' + locked.judge + '-pitch.json'
        link.click()
        setTimeout(() => URL.revokeObjectURL(link.href), 1500)
    }
    return (
        <form
            onSubmit={validate}
            onChange={() => {
                accept(false)
                fail('')
            }}
            className="card stack"
        >
            <div className="row">
                <h2>Pitch comparison</h2>
                <button type="button" className="link" onClick={edit}>
                    Unlock and clear comparison
                </button>
            </div>
            {locked.team === 'Team #001' && (
                <Load<Pilot> path="pilot">
                    {(pilot) => (
                        <button
                            className="btn"
                            type="button"
                            disabled={busy}
                            onClick={() => {
                                accept(false)
                                setAI(String(pilot.scores.pitch.score))
                            }}
                        >
                            Use archived v2 pitch · {pilot.scores.pitch.score} / 5
                        </button>
                    )}
                </Load>
            )}
            <fieldset className="stack" disabled={busy}>
                <label>
                    Advisory pitch (1–5)
                    <input
                        type="number"
                        required
                        min="1"
                        max="5"
                        step="any"
                        value={ai}
                        onChange={(e) => setAI(e.target.value)}
                    />
                </label>
                <label>
                    Illustrative gap limit (0–4)
                    <input
                        type="number"
                        required
                        min="0"
                        max="4"
                        step="any"
                        value={limit}
                        onChange={(e) => setLimit(e.target.value)}
                    />
                </label>
                {gap !== null && limit !== '' && (
                    <Tag warn={required}>
                        Gap {Number(gap.toFixed(6))} · Reason {required ? 'required' : 'optional'}
                    </Tag>
                )}
                <label>
                    Written reason
                    <textarea
                        value={reason}
                        maxLength={2000}
                        required={required}
                        onChange={(e) => explain(e.target.value)}
                    />
                </label>
                <button className="btn primary" disabled={required && !reason.trim()}>
                    Validate observation
                </button>
            </fieldset>
            {error && <Alert>{error}</Alert>}
            {valid && (
                <>
                    <Tag>Validated · No server storage</Tag>
                    <button type="button" className="btn" onClick={save}>
                        <Download />
                        Download demo JSON
                    </button>
                </>
            )}
        </form>
    )
}
const areas = ['codebase', 'architecture', 'security', 'performance', 'design', 'idea', 'pitch']
const blank = () => areas.map(() => ['', '', ''])
const row = (values: string[][], col: number) =>
    Object.fromEntries(areas.map((a, i) => [a, Number(values[i][col])]))
type Normalized = Record<string, { percentiles: Record<string, number>; total: number }>
function MathLab() {
    const [values, set] = useState(blank)
    const [blend, setBlend] = useState(['', '', ''])
    const [example, load] = useState(false)
    const ready = values.flat().every((v) => v !== '')
    const matrix = { 'Team #001': row(values, 1), 'Team #002': row(values, 2) }
    const weights = row(values, 0)
    const debouncedNorm = useDebouncedValue(
        ready ? { operation: 'normalize', matrix, weights } : null,
        250,
    )
    const blendReady = blend.every((v) => v !== '')
    const debouncedBlend = useDebouncedValue(
        blendReady
            ? {
                  operation: 'blend',
                  ai: Number(blend[0]),
                  judges: Number(blend[1]),
                  ai_percent: Number(blend[2]),
              }
            : null,
        250,
    )
    function sample() {
        set([20, 15, 15, 10, 10, 20, 10].map((w, i) => [String(w), '1', i === 5 ? '5' : '1']))
        setBlend(['25', '75', '40'])
        load(true)
    }
    return (
        <>
            <div className="row">
                <button className="btn" onClick={sample}>
                    Load illustrative Plan example
                </button>
                <button
                    className="link"
                    onClick={() => {
                        set(blank())
                        setBlend(['', '', ''])
                        load(false)
                    }}
                >
                    Clear inputs
                </button>
            </div>
            <Alert>
                {example ? 'Illustrative arithmetic · ' : ''}No approved policy. These inputs
                simulate all seven modules and never produce an event ranking.
            </Alert>
            <div className="two">
                <section className="card stack">
                    <h2>Midrank percentiles</h2>
                    <p>
                        Enter seven weights totaling 100% and two complete rows of 1–5 scores. A tie
                        gives both entries the average rank.
                    </p>
                    <table className="math">
                        <thead>
                            <tr>
                                <th>Module</th>
                                <th>Wt. %</th>
                                <th>A</th>
                                <th>B</th>
                            </tr>
                        </thead>
                        <tbody>
                            {areas.map((area, i) => (
                                <tr key={area}>
                                    <td className="capitalize">{area}</td>
                                    {values[i].map((v, j) => (
                                        <td key={j}>
                                            <input
                                                aria-label={area + ' ' + ['weight', 'A', 'B'][j]}
                                                type="number"
                                                step="any"
                                                min={j ? 1 : 0}
                                                max={j ? 5 : 100}
                                                value={v}
                                                onChange={(e) =>
                                                    set(
                                                        values.map((r, k) =>
                                                            k === i
                                                                ? r.map((x, l) =>
                                                                      j === l ? e.target.value : x,
                                                                  )
                                                                : r,
                                                        ),
                                                    )
                                                }
                                            />
                                        </td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    <p>
                        Weights total{' '}
                        {Number(
                            Object.values(weights)
                                .reduce((a, b) => a + b, 0)
                                .toFixed(6),
                        )}
                        %
                    </p>
                    {ready && debouncedNorm ? (
                        <Load<{ result: Normalized }> path="ws8/simulate" body={debouncedNorm}>
                            {({ result }) => (
                                <div className="inset stack" aria-live="polite">
                                    {Object.values(result).map((r, i) => (
                                        <details key={i}>
                                            <summary>
                                                {i ? 'B' : 'A'} weighted total · {r.total}
                                            </summary>
                                            {Object.entries(r.percentiles).map(([k, v]) => (
                                                <div className="row" key={k}>
                                                    {k}
                                                    <b>{v}</b>
                                                </div>
                                            ))}
                                        </details>
                                    ))}
                                </div>
                            )}
                        </Load>
                    ) : (
                        <Tag warn>HOLD · All fields required</Tag>
                    )}
                </section>
                <section className="card stack">
                    <h2>AI–judge blend</h2>
                    <p>
                        Use normalized totals on a 0–100 scale. The judge share is the remainder
                        after the AI share.
                    </p>
                    {blend.map((v, i) => (
                        <label key={i}>
                            {['AI total', 'Judge total', 'AI share (%)'][i]}
                            <input
                                type="number"
                                min="0"
                                max="100"
                                step="any"
                                value={v}
                                onChange={(e) =>
                                    setBlend(blend.map((x, j) => (j === i ? e.target.value : x)))
                                }
                            />
                        </label>
                    ))}
                    {blendReady && debouncedBlend ? (
                        <Load<{ result: { blended: number } }>
                            path="ws8/simulate"
                            body={debouncedBlend}
                        >
                            {({ result }) => (
                                <div className="inset" role="status">
                                    Blended total <div className="value">{result.blended}</div>
                                </div>
                            )}
                        </Load>
                    ) : (
                        <Tag warn>HOLD · Enter an explicit blend</Tag>
                    )}
                    <p className="hint">
                        This isolated calculation takes totals after gap checks. For a full panel,
                        the API checks raw ratings and written reasons before it normalizes each
                        side.
                    </p>
                </section>
            </div>
        </>
    )
}
function parseSeries(raw: string): number[] | null {
    const tokens = raw
        .split(/[ ,]+/)
        .map((t) => t.trim())
        .filter(Boolean)
    if (tokens.length === 0) return []
    const nums = tokens.map(Number)
    if (nums.some((n) => !Number.isFinite(n) || n < 1 || n > 5)) return null
    return nums
}
function Calibration() {
    const [a, setA] = useState(''),
        [b, setB] = useState('')
    const x = parseSeries(a)
    const y = parseSeries(b)
    const hasInput = a.trim().length > 0 && b.trim().length > 0
    const validationError = !hasInput
        ? null
        : x === null || y === null
          ? 'Enter numbers between 1 and 5 separated by commas or spaces.'
          : x.length < 2 || y.length < 2
            ? 'Enter at least two scores in each series.'
            : x.length !== y.length
              ? `Series lengths must match (${x.length} vs ${y.length}).`
              : null
    const validPair =
        hasInput && !validationError && x !== null && y !== null ? { x, y } : null
    const debouncedPair = useDebouncedValue(validPair, 250)
    return (
        <section className="card stack">
            <div className="row">
                <h2>Rank correlation and error</h2>
                <Tag warn>Q2 · Gold data pending</Tag>
            </div>
            <p>
                Enter two matched series of 1–5 scores separated by commas. This calculator
                illustrates one criterion. Official calibration requires ten matched projects, all
                seven areas and three to five blind judges.
            </p>
            <div className="two">
                <label>
                    Series A<input value={a} onChange={(e) => setA(e.target.value)} />
                </label>
                <label>
                    Series B<input value={b} onChange={(e) => setB(e.target.value)} />
                </label>
            </div>
            {validationError && <Alert>{validationError}</Alert>}
            {validPair && debouncedPair && (
                <Load<{ result: { mae: number; spearman: number | null } }>
                    path="ws8/simulate"
                    body={{ operation: 'correlation', ...debouncedPair }}
                >
                    {({ result: r }) => (
                        <div className="two">
                            <svg
                                viewBox="0 0 260 214"
                                className="w-full max-h-72"
                                role="img"
                                aria-label="Matched scores. Series A horizontal and B vertical."
                            >
                                {[1, 2, 3, 4, 5].map((n) => (
                                    <g key={n} stroke="var(--border)">
                                        <path
                                            d={
                                                'M' +
                                                n * 46 +
                                                ' 18 V178 M46 ' +
                                                (218 - 40 * n) +
                                                ' H230'
                                            }
                                        />
                                        <text
                                            x={n * 46}
                                            y="199"
                                            stroke="none"
                                            fill="currentColor"
                                            fontSize="11"
                                        >
                                            {n}
                                        </text>
                                        <text
                                            x="26"
                                            y={222 - 40 * n}
                                            stroke="none"
                                            fill="currentColor"
                                            fontSize="11"
                                        >
                                            {n}
                                        </text>
                                    </g>
                                ))}
                                {debouncedPair.x.map((v, i) => (
                                    <circle
                                        key={i}
                                        cx={v * 46}
                                        cy={218 - 40 * debouncedPair.y[i]}
                                        r="5"
                                        fill="var(--accent)"
                                        opacity=".75"
                                    />
                                ))}
                            </svg>
                            <div className="inset stack" role="status">
                                <b>Spearman ρ</b>
                                <span className="value">
                                    {r.spearman === null ? 'null' : r.spearman.toFixed(3)}
                                </span>
                                {r.spearman === null && <Tag warn>HOLD · Constant series</Tag>}
                                <p>Mean absolute error · {r.mae.toFixed(3)}</p>
                            </div>
                        </div>
                    )}
                </Load>
            )}
        </section>
    )
}
export default function JudgeLab({ go }: { go: (i: number) => void }) {
    const [view, change] = useState('Blind scorecard')
    return (
        <>
            <Title label="Judge & WS8" title="Independent judgment first">
                Practice the blind scorecard or explore the arithmetic with your own inputs. No
                example ballot is prefilled or retained on the server.
            </Title>
            <Tabs
                label="Judge tools"
                items={['Blind scorecard', 'WS8 math', 'Calibration']}
                value={view}
                onChange={change}
            />
            <div hidden={view !== 'Blind scorecard'}>
                <Load<Rubric> path="rubric">{(r) => <Scorecard rubric={r} />}</Load>
            </div>
            {view === 'WS8 math' ? <MathLab /> : view === 'Calibration' ? <Calibration /> : null}
            <Next go={go} to={7}>
                Review release gates
            </Next>
        </>
    )
}
