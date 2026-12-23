import { ArrowUpRight, FileText, Github } from 'lucide-react'
import { Load, Next, Tag, Title } from '../components/UI'
import type { Bench, Health, OverviewData } from '../api/client'

function Matrix({ b }: { b: Bench }) {
    const { Q7, I, L5, replay } = b.checks
    const rows = [
        [
            'Q1',
            'Repeatability',
            b.cohort.stable_triples +
                ' / ' +
                b.cohort.total_triples +
                ' identical triples · max SD ' +
                b.cohort.q1_max_sd.toFixed(1),
            'Repeat across all seven modules',
        ],
        [
            'Q2 / T8.5',
            'Calibration',
            b.calibration.status.replaceAll('_', ' ') +
                ' · ' +
                b.calibration.judges_supplied +
                ' judges',
            b.calibration.required_projects + ' matched projects with 3–5 blind judges',
        ],
        [
            'Q3–Q6',
            'Paired edits',
            b.pairs.filter((p) => p.after.meets).length + ' / ' + b.pairs.length + ' passed',
            'Identity stripping, multi-stack trials and bias sign-off',
        ],
        [
            'Q7',
            'False claims',
            Q7.flagged_fake_count +
                ' / ' +
                Q7.planted_fake_count +
                ' flagged · ' +
                Q7.false_positive_count +
                ' / ' +
                Q7.clean_supported_count +
                ' false positives',
            'Validate the WS4 claim extraction process',
        ],
        [
            'Q8',
            'Reader gaps',
            b.cohort.after_unequal + ' / ' + b.cohort.comparisons + ' unequal medians',
            'Approve the disagreement limit',
        ],
        [
            'F1–F6',
            'Functional checks',
            'F3, F4 and F6 covered locally, including ties and retries',
            '50 anonymized samples and 5+ repositories',
        ],
        [
            'I1–I3',
            'Injection',
            I.quarantined +
                ' / ' +
                I.total +
                ' quarantined · ' +
                I.malformed_rejected +
                ' / ' +
                I.malformed_cases +
                ' malformed outputs rejected',
            'Integrate the WS5 scanner and measure live shifts',
        ],
        [
            'L1–L4',
            'Load and recovery',
            replay.completed +
                ' replays · ' +
                replay.accepted_slots +
                ' slots in ' +
                replay.elapsed_seconds +
                ' s',
            '100 complete submissions, 10 workers and database recovery',
        ],
        [
            'L5',
            'Malformed inputs',
            L5.passed + ' / ' + L5.local_cases + ' local cases',
            'Exercise repository limits at intake',
        ],
        [
            'L6',
            'Week-later rerun',
            'Baseline frozen · earliest ' + b.l6.earliest_utc,
            'Approve tolerance and perform the rerun',
        ],
        [
            'S1–S4',
            'Security',
            'Offline forms and input guards checked locally',
            'Sandbox containment, role-based access and log privacy review',
        ],
        [
            'U1–U4',
            'Judge flow',
            'Offline form exports tested',
            'Real judge rehearsal, appeals timing and fallback test',
        ],
    ]
    return (
        <section className="card stack">
            <div className="row">
                <h2>Verification matrix</h2>
                <Tag>{b.checks.tests} Python tests passed</Tag>
            </div>
            <div className="table-scroll">
                <table className="min-w-[680px]">
                    <thead>
                        <tr>
                            <th>Check</th>
                            <th>Scope</th>
                            <th>Local synthetic evidence</th>
                            <th>Pending event work</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows.map(([id, name, local, event]) => (
                            <tr key={id}>
                                <td className="whitespace-nowrap">
                                    <code>{id}</code>
                                </td>
                                <td>
                                    <b>{name}</b>
                                </td>
                                <td>{local}</td>
                                <td>{event}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
            <details>
                <summary>Inspect all {b.pairs.length} paired edits</summary>
                {b.pairs.map((p, i) => (
                    <div className="row item" key={i}>
                        <span>
                            {p.scenario} · {p.area}
                        </span>
                        <Tag warn={!p.after.meets}>Shift {p.after.shift.toFixed(2)}</Tag>
                    </div>
                ))}
            </details>
        </section>
    )
}
export default function Verification({ go }: { go: (i: number) => void }) {
    return (
        <>
            <Title label="Verification · release gates" title="Event status stays on HOLD">
                The synthetic trials document engineering behavior. There are no human calibration
                ballots, approved policy settings or official rankings.
            </Title>
            <section className="card stack">
                <div className="row">
                    <h2>Outstanding approvals and checks</h2>
                    <Tag warn>Controlled demonstrations only</Tag>
                </div>
                <Load<OverviewData> path="overview">
                    {(o) => (
                        <div>
                            {o.gates.map((g) => (
                                <div className="item flex items-center gap-4" key={g}>
                                    <Tag warn>Pending</Tag>
                                    {g}
                                </div>
                            ))}
                        </div>
                    )}
                </Load>
            </section>
            <Load<Bench> path="benchmarks">{(b) => <Matrix b={b} />}</Load>
            <section className="card stack">
                <h2>Architecture and reproduction</h2>
                <p>
                    Python recorded the WS7 idea and pitch readings offline. Rust and Axum replay
                    the reviewed evidence and compute deterministic checks for this React explorer.
                    The WS8 lab can simulate seven-area arithmetic. The other five scoring modules
                    remain external, and only people assess delivery.
                </p>
                <pre>
                    {[
                        '.\\Kairos.ps1 test',
                        '.\\Kairos.ps1 verify',
                        'cargo test --locked',
                        'npm --prefix web run build',
                        'cargo run --locked --bin server',
                    ].join('\n')}
                </pre>
                <div className="flex flex-wrap gap-4">
                    <a
                        className="btn"
                        target="_blank"
                        rel="noreferrer"
                        href="/demo/Kairos_Scoring_Review.pdf"
                    >
                        <FileText />
                        Review brief
                        <ArrowUpRight />
                    </a>
                    <a
                        className="btn"
                        target="_blank"
                        rel="noreferrer"
                        href="https://github.com/Fazil29IND/Kairos"
                    >
                        <Github />
                        Fazil29IND/Kairos
                        <ArrowUpRight />
                    </a>
                </div>
                <Load<Health> path="health">
                    {(h) => (
                        <details>
                            <summary>Snapshot digests · SHA-256</summary>
                            {Object.entries(h.digests).map(([k, v]) => (
                                <div className="item" key={k}>
                                    <b>{k}</b>
                                    <p>
                                        <code>{v}</code>
                                    </p>
                                </div>
                            ))}
                        </details>
                    )}
                </Load>
            </section>
            <Next go={go} to={0}>
                Return to overview
            </Next>
        </>
    )
}
