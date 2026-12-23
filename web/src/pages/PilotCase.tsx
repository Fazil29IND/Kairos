import { useRef, useState } from 'react'
import { ArrowUpRight, Play } from 'lucide-react'
import { Load, Next, Tabs, Tag, Title } from '../components/UI'
import { roles, type Area, type Pilot } from '../api/client'

function Materials({ data }: { data: Pilot }) {
    const audio = useRef<HTMLAudioElement>(null)
    const [time, seek] = useState(-1)
    const [view, setView] = useState<'Lines' | 'PDF'>('Lines')
    const [pdfError, setPdfError] = useState(false)
    const [error, setError] = useState(false)
    return (
        <div className="two">
            <section className="card stack">
                <div className="row">
                    <h2>Slide deck</h2>
                    <Tabs
                        label="Preview"
                        items={['Lines', 'PDF'] as const}
                        value={view}
                        onChange={(next) => {
                            setView(next)
                            setPdfError(false)
                        }}
                    />
                </div>
                {view === 'PDF' ? (
                    pdfError ? (
                        <div className="inset stack">
                            <p>
                                Inline PDF preview is unavailable in this browser. Open the deck
                                directly or switch back to extracted lines.
                            </p>
                            <a
                                className="btn self-start"
                                href="/demo/deck.pdf"
                                target="_blank"
                                rel="noreferrer"
                            >
                                Open PDF <ArrowUpRight />
                            </a>
                        </div>
                    ) : (
                        <>
                            <iframe
                                title="Team 001 pilot deck"
                                src="/demo/deck.pdf"
                                className="w-full h-[480px]"
                                onError={() => setPdfError(true)}
                            />
                            <p className="hint md:hidden">
                                On mobile browsers, use Open PDF below if the inline viewer appears
                                blank.
                            </p>
                        </>
                    )
                ) : (
                    <div>
                        {Object.entries(data.media.deck).map(([id, p]) => (
                            <div key={id} className="passage" title={p.where}>
                                <code>{id}</code>
                                <span>{p.text}</span>
                            </div>
                        ))}
                    </div>
                )}
                <a
                    className="link self-start"
                    href="/demo/deck.pdf"
                    target="_blank"
                    rel="noreferrer"
                >
                    Open PDF <ArrowUpRight />
                </a>
            </section>
            <section className="card stack">
                <div className="row">
                    <h2>Whisper transcript</h2>
                    <Tag>{data.media.metadata.seconds.toFixed(2)} s</Tag>
                </div>
                <audio
                    aria-label="Team 001 pitch"
                    ref={audio}
                    className="w-full"
                    controls
                    preload="metadata"
                    src="/demo/pitch.wav"
                    onPlay={() => setError(false)}
                    onTimeUpdate={(e) => seek(e.currentTarget.currentTime)}
                    onError={() => setError(true)}
                />
                {error && (
                    <p role="alert">
                        Unable to play the recording. The transcript is still available.
                    </p>
                )}
                <div>
                    {Object.entries(data.media.audio).map(([id, p]) => {
                        const nums = p.where.match(/[0-9.]+/g)
                        const [start = 0, end = 0] = nums ? nums.map(Number) : []
                        return (
                            <button
                                key={id}
                                className="passage"
                                aria-current={time >= start && time < end ? 'true' : undefined}
                                onClick={() => {
                                    if (audio.current) {
                                        setError(false)
                                        audio.current.currentTime = start
                                        seek(start)
                                        audio.current.play().catch((e: DOMException) => {
                                            if (e?.name !== 'AbortError') setError(true)
                                        })
                                    }
                                }}
                            >
                                <code>
                                    <Play />
                                    0:{String(start).padStart(2, '0')}
                                </code>
                                <span>
                                    {p.text
                                        .split(/(as shelter)/)
                                        .map((s, i) =>
                                            s === 'as shelter' ? <mark key={i}>{s}</mark> : s,
                                        )}
                                </span>
                            </button>
                        )
                    })}
                </div>
                <Tag warn>Review transcription · 20.00–24.00 s</Tag>
            </section>
        </div>
    )
}
function Heatmap({ data }: { data: Pilot }) {
    const [area, setArea] = useState<Area>('idea')
    const [run, setRun] = useState('1')
    const rows = data.scores[area].runs.filter((r) => r.run === Number(run))
    return (
        <section className="card stack">
            <div className="row">
                <h2>Passage readings</h2>
                <div className="flex flex-wrap gap-3">
                    <Tabs
                        label="Criterion"
                        items={['idea', 'pitch'] as const}
                        value={area}
                        onChange={setArea}
                    />
                    <label className="flex items-center">
                        Run
                        <select value={run} onChange={(e) => setRun(e.target.value)}>
                            {[1, 2, 3].map((i) => (
                                <option key={i}>{i}</option>
                            ))}
                        </select>
                    </label>
                </div>
            </div>
            <p>
                Each cell shows a cosine similarity. The unique positive maximum is bold. A role
                reading alone cannot verify a claim.
            </p>
            <div className="table-scroll">
                <table className="heat">
                    <thead>
                        <tr>
                            <th>v2</th>
                            {rows.map((r) => (
                                <th colSpan={4} key={r.model}>
                                    {r.model === 'qwen3' ? 'Qwen3' : 'SmolLM2'} · {r.score} / 5
                                </th>
                            ))}
                        </tr>
                        <tr>
                            <th>Passage</th>
                            {[...roles, ...roles].map((r, i) => (
                                <th key={i}>{r}</th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {Object.keys(rows[0].readings).map((id) => (
                            <tr key={id}>
                                <th title={data.evidence[id].text}>{id}</th>
                                {rows.map((row) =>
                                    roles.map((role) => {
                                        const v = row.readings[id][role],
                                            values = Object.values(row.readings[id])
                                        const best =
                                            v > 0 &&
                                            v === Math.max(...values) &&
                                            values.filter((x) => x === v).length === 1
                                        return (
                                            <td
                                                key={row.model + role}
                                                title={data.evidence[id].text + ' · ' + v}
                                                style={{
                                                    backgroundColor:
                                                        v > 0
                                                            ? 'rgba(24,185,151,' +
                                                              Math.min(0.42, v * 0.7) +
                                                              ')'
                                                            : 'rgba(238,154,97,' +
                                                              Math.abs(v) * 0.42 +
                                                              ')',
                                                    fontWeight: best ? 780 : 430,
                                                }}
                                            >
                                                {v.toFixed(3)}
                                            </td>
                                        )
                                    }),
                                )}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
            {rows.map((r) => (
                <details key={r.model}>
                    <summary>
                        {r.model} · run {r.run} · citations and rationale
                    </summary>
                    <p>{r.justification}</p>
                    <code>{r.citations.join(' · ')}</code>
                </details>
            ))}
            <p className="hint">
                Review flags · {data.scores[area].flags.join(' · ').replaceAll('_', ' ')}
            </p>
        </section>
    )
}
export default function PilotCase({ go }: { go: (i: number) => void }) {
    return (
        <>
            <Title label="Pilot case · Team #001" title="Unclaimed school meals">
                Follow a synthetic submission from the two-slide deck and recorded pitch to the six
                archived v2 readings per area.
            </Title>
            <Load<Pilot> path="pilot">
                {(data) => (
                    <>
                        <Materials data={data} />
                        <div className="two">
                            <section className="card stack">
                                <h2>Claim ledger</h2>
                                <div className="inset">
                                    <code>demo.log:L1</code>
                                    <p>{data.demo}</p>
                                </div>
                                {data.claims.map((c) => (
                                    <div key={c.source} className="stack">
                                        <div className="row">
                                            <code>{c.source}</code>
                                            <Tag warn={c.review}>{c.status}</Tag>
                                        </div>
                                        <q>{c.quote}</q>
                                    </div>
                                ))}
                                <p>
                                    The log covers two sequential attempts. It provides no
                                    concurrent load test.
                                </p>
                            </section>
                            <section className="card stack">
                                <h2>Prior work · MiniLM</h2>
                                <p>
                                    Cosine similarity helps locate related projects. It contributes
                                    no score.
                                </p>
                                {data['similar-projects'].hits.map((h) => (
                                    <div key={h.id} title={h.summary}>
                                        <div className="row mb-2">
                                            <a
                                                className="link"
                                                href={h.url}
                                                target="_blank"
                                                rel="noreferrer"
                                            >
                                                {h.title}
                                                <ArrowUpRight />
                                            </a>
                                            <code>{h.cosine.toFixed(4)}</code>
                                        </div>
                                        <div className="meter">
                                            <div style={{ width: h.cosine * 100 + '%' }} />
                                        </div>
                                    </div>
                                ))}
                            </section>
                        </div>
                        <Heatmap data={data} />
                    </>
                )}
            </Load>
            <Next go={go} to={3}>
                Try the scoring sandbox
            </Next>
        </>
    )
}
