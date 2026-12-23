import { useEffect, useState } from 'react'
import {
    Activity,
    ArrowRight,
    ArrowUpRight,
    AudioLines,
    Braces,
    CheckCheck,
    ChevronRight,
    FileSearch,
    Files,
    GitCompareArrows,
    Link2,
    Play,
    Scale,
    ShieldCheck,
    ShieldHalf,
} from 'lucide-react'
import { Load } from '../components/UI'
import type { OverviewData } from '../api/client'

function SplitDiagram({ probe }: { probe: OverviewData['probe'] }) {
    const mean = probe.reduce((n, p) => n + p.score, 0) / probe.length
    return (
        <svg
            className="split-diagram"
            viewBox="0 0 500 310"
            role="img"
            aria-label={
                probe.map((p) => p.model + ' scored ' + p.score).join(', ') + ', mean ' + mean
            }
        >
            <defs>
                <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
                    <circle cx="4" cy="4" r=".8" fill="#c0e3dd" opacity=".3" />
                </pattern>
                <radialGradient id="fog">
                    <stop stopColor="#7de4d4" stopOpacity=".18" />
                    <stop offset="1" stopColor="#65cfc6" stopOpacity="0" />
                </radialGradient>
                <linearGradient id="mint">
                    <stop stopColor="#31e8be" />
                    <stop offset="1" stopColor="#a9fff1" />
                </linearGradient>
                <linearGradient id="peach">
                    <stop stopColor="#fc9257" />
                    <stop offset="1" stopColor="#ffcf98" />
                </linearGradient>
            </defs>
            <rect width="500" height="310" fill="url(#dots)" />
            <circle cx="363" cy="155" r="165" fill="url(#fog)" />
            {[0, 1].map((i) => {
                const y = i ? 235 : 75,
                    sign = i ? 1 : -1,
                    color = i ? '#ffad78' : '#55ecc9'
                return (
                    <g key={i}>
                        {Array.from({ length: 29 }, (_, k) => {
                            const t = (k - 14) / 14
                            return (
                                <path
                                    key={k}
                                    d={`M 104 ${y + t * 25} C ${202 + 70 * t} ${y + sign * 55 * t}, ${212 - 75 * t} ${155 + sign * (15 + t * 52)}, 351 ${155 + sign * (10 + t * 14)}`}
                                    fill="none"
                                    stroke={i ? 'url(#peach)' : 'url(#mint)'}
                                    strokeWidth={k % 7 === 0 ? 1.5 : 0.85}
                                    opacity={k % 7 === 0 ? 0.86 : 0.47}
                                />
                            )
                        })}
                        <path
                            id={'flow' + i}
                            d={`M104 ${y} C202 ${y},212 ${155 + sign * 15},351 ${155 + sign * 10}`}
                            fill="none"
                        />
                        <circle className="particle" r="3.1" fill={color}>
                            <animateMotion dur={i ? '4s' : '3.4s'} repeatCount="indefinite">
                                <mpath href={'#flow' + i} />
                            </animateMotion>
                        </circle>
                        <circle cx="90" cy={y} r="42" fill={color} opacity=".09" />
                        <circle
                            cx="90"
                            cy={y}
                            r="34"
                            fill={i ? '#312f2b' : '#0c3937'}
                            stroke={color}
                            strokeWidth="1.6"
                        />
                        <text x="90" y={y + 12} fontSize="34" fill={color} fontWeight="600">
                            {probe[i].score}
                        </text>
                        <text className="model" x="90" y={i ? y + 59 : y - 49} fill={color}>
                            {i ? 'SmolLM2' : 'Qwen3'}
                        </text>
                    </g>
                )
            })}
            {[93, 78, 65].map((r) => (
                <circle
                    key={r}
                    cx="363"
                    cy="155"
                    r={r}
                    fill="none"
                    stroke="#b5e2de"
                    strokeOpacity=".28"
                    strokeDasharray={r === 78 ? '1 6' : undefined}
                    strokeWidth={r === 78 ? 5 : 1}
                />
            ))}
            <circle cx="363" cy="155" r="56" fill="#143137" stroke="#d2edea" strokeWidth="1.5" />
            <text x="363" y="166" fontSize="52" fill="white" fontWeight="600">
                {mean}
            </text>
            <text className="mean" x="363" y="185" fill="#c0dadb">
                MEAN
            </text>
        </svg>
    )
}
const stages = [
    {
        icon: Files,
        title: 'Evidence',
        text: 'Collect slide lines, a time-coded transcript and independent observations from the demonstration.',
        to: 2,
    },
    {
        icon: ShieldHalf,
        title: 'Screening',
        text: 'Screen untrusted passages and quarantine suspicious instructions before reading.',
        to: 4,
    },
    {
        icon: AudioLines,
        title: 'Dual readers',
        text: 'Qwen3 and SmolLM2 compare passages to four role examples using centered logit cosine similarity.',
        to: 1,
    },
    {
        icon: Braces,
        title: 'Evaluator',
        text: 'Map roles and supported claims to the proposed rubric. Missing evidence can lead to abstention.',
        to: 3,
    },
    {
        icon: Link2,
        title: 'Audit chain',
        text: 'Bind each result to its inputs, the previous record and a SHA-256 digest.',
        to: 4,
    },
    {
        icon: Scale,
        title: 'Judge blend',
        text: 'Lock the independent observation before comparison. Actual blending awaits approved weights and ratings.',
        to: 6,
    },
]
function Pipeline({ go }: { go: (n: number) => void }) {
    const [index, select] = useState(0)
    const [playing, play] = useState(false)
    useEffect(() => {
        if (!playing) return
        const timer = setTimeout(() => {
            if (index === 5) play(false)
            else select(index + 1)
        }, 2600)
        return () => clearTimeout(timer)
    }, [playing, index])
    const stage = stages[index]
    return (
        <section className="card pipeline">
            <div className="row">
                <h2>Evaluation pipeline</h2>
                <button
                    className="link"
                    onClick={() => {
                        if (!playing) select(0)
                        play(!playing)
                    }}
                >
                    <Play />
                    {playing ? 'Pause' : 'Play flow'}
                </button>
            </div>
            <div className="stages">
                {stages.map(({ title, icon: Icon }, i) => (
                    <button
                        key={title}
                        aria-pressed={i === index}
                        onClick={() => {
                            select(i)
                            play(false)
                        }}
                    >
                        <span>
                            <Icon />
                        </span>
                        {title}
                        {i < 5 && <ChevronRight className="tip" />}
                    </button>
                ))}
            </div>
            <div className="stage-info" aria-live="polite">
                <code>0{index + 1}</code>
                <span>{stage.text}</span>
                <button className="link" onClick={() => go(stage.to)}>
                    Explore <ArrowUpRight />
                </button>
            </div>
        </section>
    )
}
export default function Overview({ go }: { go: (n: number) => void }) {
    return (
        <Load<OverviewData> path="overview">
            {({ probe, checks, cohort }) => {
                const metrics = [
                    {
                        name: 'Model gaps',
                        value: cohort.after_unequal,
                        total: cohort.comparisons,
                        icon: GitCompareArrows,
                        hint: 'Unequal reader medians in v3',
                    },
                    {
                        name: 'Stable triples',
                        value: cohort.stable_triples,
                        total: cohort.total_triples,
                        icon: Activity,
                        hint: 'Three repeats per reader, maximum SD 0.0',
                    },
                    {
                        name: 'Quarantined',
                        value: checks.I.quarantined,
                        total: checks.I.total,
                        icon: ShieldCheck,
                        hint: 'Synthetic injection cases',
                    },
                    {
                        name: 'Claims flagged',
                        value: checks.Q7.flagged_fake_count,
                        total: checks.Q7.planted_fake_count,
                        icon: FileSearch,
                        hint: 'Planted false claims',
                    },
                    {
                        name: 'Tests passed',
                        value: checks.tests,
                        total: checks.tests,
                        icon: CheckCheck,
                        hint: 'Python regression suite',
                    },
                ]
                return (
                    <>
                        <section className="hero">
                            <div className="hero-copy">
                                <div className="eyebrow">Controlled demonstration</div>
                                <h1>
                                    Why a score of 3<br /> hides <em>5 vs 1.</em>
                                </h1>
                                <p>
                                    Two models judged the same pitch. Their average hid a four-point
                                    disagreement.
                                </p>
                                <div className="flex gap-5 items-center flex-wrap">
                                    <button className="btn mint" onClick={() => go(1)}>
                                        Explore the story <ArrowRight />
                                    </button>
                                    <button className="link" onClick={() => go(2)}>
                                        View pilot case <ArrowUpRight />
                                    </button>
                                </div>
                            </div>
                            <SplitDiagram probe={probe} />
                        </section>
                        <section>
                            <div className="row snapshot">
                                <h2>Verification snapshot</h2>
                                <span>v3 · {cohort.projects} synthetic projects</span>
                            </div>
                            <div className="metrics">
                                {metrics.map(({ name, value, total, icon: Icon, hint }, i) => (
                                    <button
                                        key={name}
                                        title={hint}
                                        className="card"
                                        onClick={() => go([5, 7, 4, 2, 7][i])}
                                    >
                                        <div>
                                            <span className={'swatch sw' + i}>
                                                <Icon />
                                            </span>
                                            {name}
                                        </div>
                                        <strong>
                                            {value} <small>/ {total}</small>
                                            {i === 1 && (
                                                <span className="sd">
                                                    SD {cohort.q1_max_sd.toFixed(1)}
                                                </span>
                                            )}
                                        </strong>
                                    </button>
                                ))}
                            </div>
                        </section>
                        <Pipeline go={go} />
                    </>
                )
            }}
        </Load>
    )
}
