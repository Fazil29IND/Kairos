import { useRef, useState } from 'react'
import { X } from 'lucide-react'
import { Next, Tabs, Tag, Title } from '../components/UI'
import { versionName, versions, useRequest, type Cohort, type Comparison } from '../api/client'

export default function CohortPage({ go }: { go: (i: number) => void }) {
    const [limit, setLimit] = useState<number | null>(null)
    const [filter, setFilter] = useState('All areas')
    const [changed, setChanged] = useState(false)
    const [focus, show] = useState('Team #129')
    const drawer = useRef<HTMLDialogElement>(null)
    const { data, error, retry } = useRequest<Cohort>(
        'cohort' + (limit === null ? '' : '?limit=' + limit),
    )
    const rows = data?.rows.filter(
        (r) => (filter === 'All areas' || r.area === filter.toLowerCase()) && (!changed || r.cause),
    )
    function inspect(team: string) {
        show(team)
        drawer.current?.showModal()
    }
    return (
        <>
            <Title label="Cohort analysis · Q8" title="30 projects, 60 comparisons">
                Compare the two reader medians in each area. A limit escalates gaps strictly above
                it. Smaller differences and existing review flags stay visible.
            </Title>
            <section className="card stack">
                <div className="row">
                    <h2>Disagreement threshold</h2>
                    <Tag warn>
                        {limit === null
                            ? 'No policy set'
                            : 'Illustration only · ' + limit + ' points'}
                    </Tag>
                </div>
                <div className="flex gap-4 items-center">
                    <span>0</span>
                    <input
                        type="range"
                        min={0}
                        max={4}
                        step={1}
                        aria-label="Disagreement limit"
                        aria-valuetext={limit === null ? 'Not set' : String(limit)}
                        value={limit ?? 0}
                        onPointerDown={() => {
                            if (limit === null) setLimit(0)
                        }}
                        onChange={(e) => setLimit(e.target.valueAsNumber)}
                    />
                    <span>4</span>
                    <button
                        className="btn shrink-0"
                        onClick={() => setLimit(limit === null ? 0 : null)}
                    >
                        {limit === null ? 'Try 0' : 'Clear'}
                    </button>
                </div>
                <div className="three" aria-live="polite">
                    {versions.map((v) => {
                        const n =
                            data && (limit === null ? data.stats[v].unequal : data.sweep[v].above)
                        return (
                            <div className="inset stack" key={v}>
                                <div className="row">
                                    <b>{versionName[v]}</b>
                                    <strong>{n ?? '…'} / 60</strong>
                                </div>
                                <div className="meter">
                                    <div style={{ width: ((n ?? 0) * 100) / 60 + '%' }} />
                                </div>
                                <p className="hint">
                                    {limit === null ? 'Unequal medians' : 'Gaps above ' + limit} ·{' '}
                                    {data?.sweep[v].review ?? '…'} in review
                                </p>
                            </div>
                        )
                    })}
                </div>
            </section>
            {error && (
                <button className="btn" onClick={retry}>
                    {error} · Retry
                </button>
            )}
            <section className="card stack">
                <div className="row">
                    <h2>Reader medians</h2>
                    <button className="btn primary" onClick={() => inspect('Team #129')}>
                        Inspect Team #129
                    </button>
                </div>
                <div className="row">
                    <Tabs
                        label="Filter by criterion"
                        items={['All areas', 'Idea', 'Pitch']}
                        value={filter}
                        onChange={setFilter}
                    />
                    <label className="flex gap-2 items-center">
                        <input
                            type="checkbox"
                            checked={changed}
                            onChange={(e) => setChanged(e.target.checked)}
                        />
                        Changed in v3 only
                    </label>
                </div>
                <p className="hint">
                    {rows?.length ?? '…'} rows · Qwen3 / SmolLM2 · Select a team for evidence.
                    Highlighted gaps exceed the illustrative limit.
                </p>
                <div className="table-scroll max-h-[560px]">
                    <table className="cohort">
                        <thead className="sticky top-0">
                            <tr>
                                <th>Team</th>
                                <th>Area</th>
                                {versions.map((v) => (
                                    <th key={v}>{versionName[v]}</th>
                                ))}
                                <th>v3 change</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows?.map((r) => (
                                <tr key={r.team + r.area}>
                                    <td>
                                        <button
                                            className="link whitespace-nowrap"
                                            onClick={() => inspect(r.team)}
                                        >
                                            {r.team}
                                        </button>
                                    </td>
                                    <td className="capitalize">{r.area}</td>
                                    {versions.map((v) => (
                                        <td key={v}>
                                            <span
                                                className={
                                                    limit !== null && r[v].model_gap > limit
                                                        ? 'tag warn'
                                                        : 'whitespace-nowrap'
                                                }
                                            >
                                                {r[v].centers.qwen3} / {r[v].centers.smollm2}
                                                {limit !== null && r[v].model_gap > limit
                                                    ? ' ↑'
                                                    : ''}
                                            </span>
                                        </td>
                                    ))}
                                    <td>
                                        {!r.cause ? (
                                            'Unchanged'
                                        ) : (
                                            <Tag>
                                                {r.v25.model_gap ? 'Gap closed' : 'Both changed'}
                                            </Tag>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </section>
            <dialog ref={drawer} aria-labelledby="team-title" className="team-drawer">
                <div className="stack">
                    <div className="row">
                        <h2 id="team-title">{focus}</h2>
                        <button
                            className="icon"
                            aria-label="Close details"
                            onClick={() => drawer.current?.close()}
                        >
                            <X />
                        </button>
                    </div>
                    <Tag warn>HOLD · Synthetic comparison</Tag>
                    {data?.rows
                        .filter((r) => r.team === focus)
                        .map((r) => (
                            <Case key={r.area} row={r} />
                        ))}
                </div>
            </dialog>
            <Next go={go} to={6}>
                Explore judge controls
            </Next>
        </>
    )
}
function Case({ row: r }: { row: Comparison }) {
    return (
        <div className="stack item">
            <h3 className="capitalize">{r.area}</h3>
            <div className="row">
                {versions.map((v) => (
                    <div key={v} className="inset">
                        <b>{versionName[v]}</b>
                        <p>
                            {r[v].centers.qwen3} / {r[v].centers.smollm2}
                        </p>
                    </div>
                ))}
            </div>
            <p>{r.cause ?? 'The paired reader and v3 returned the same medians.'}</p>
            {r.before && r.after && (
                <details>
                    <summary>Compare evidence links</summary>
                    {[r.before, r.after].map((pair, i) => (
                        <div key={i}>
                            <b>{i ? 'v3' : 'v2.5'}</b>
                            {pair.map((map, k) => (
                                <p key={k}>
                                    <code>
                                        {k ? 'SmolLM2' : 'Qwen3'} ·{' '}
                                        {Object.entries(map)
                                            .map(([key, id]) => key + ' ' + id)
                                            .join(', ')}
                                    </code>
                                </p>
                            ))}
                        </div>
                    ))}
                </details>
            )}
            <p className="hint">{r.v3.flags.join(' · ').replaceAll('_', ' ')}</p>
        </div>
    )
}
