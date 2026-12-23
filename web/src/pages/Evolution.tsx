import { useState } from 'react'
import { Load, Next, Tabs, Title } from '../components/UI'
import { versions, versionName, type Area, type Cohort, type Probe } from '../api/client'

const conditions = ['Original', 'Blanked', 'Reversed'] as const
const changes = [
    'Compare each passage with role examples using centered logit cosine similarity. Apply the rubric in code.',
    'Give each reader a second view of a supported idea claim with its demonstration context.',
    'Average three views of supported quotes. Separate limits and exceptions from the core problem and action.',
]
export default function Evolution({ go }: { go: (i: number) => void }) {
    const [area, setArea] = useState<Area>('pitch')
    const [condition, setCondition] = useState<(typeof conditions)[number]>('Original')
    const index = conditions.indexOf(condition)
    return (
        <>
            <Title label="Model evolution" title="When the evidence disappeared">
                The first version asked each model for a score. Even after the evidence was removed,
                both models kept giving their original answers.
            </Title>
            <section className="card stack">
                <div className="row">
                    <h2>v1 · Controlled probe</h2>
                    <Tabs
                        label="Criterion"
                        items={['idea', 'pitch'] as const}
                        value={area}
                        onChange={setArea}
                    />
                </div>
                <Tabs
                    label="Probe conditions"
                    items={conditions}
                    value={condition}
                    onChange={setCondition}
                />
                <p>
                    {
                        [
                            'The original synthetic submission and its claim checks.',
                            'Every passage is a placeholder. All claim checks are removed.',
                            'The same evidence appears in reverse order. Watch the first citation change.',
                        ][index]
                    }
                </p>
                <Load<Probe[]> path="v1-probe">
                    {(data) => (
                        <div className="two" aria-live="polite">
                            {data
                                .filter(
                                    (p) =>
                                        p.area === area &&
                                        p.condition === ['intact', 'masked', 'reordered'][index],
                                )
                                .map((p) => (
                                    <div key={p.model} className="inset stack">
                                        <div className="row">
                                            <h3>{p.model === 'qwen3' ? 'Qwen3' : 'SmolLM2'}</h3>
                                            <span className="value">{p.score} / 5</span>
                                        </div>
                                        <div className="flex gap-2">
                                            {[1, 2, 3, 4, 5].map((v) => (
                                                <div
                                                    key={v}
                                                    className="h-2 flex-1 rounded-lg"
                                                    style={{
                                                        background:
                                                            v <= p.score
                                                                ? p.score === 5
                                                                    ? 'var(--accent)'
                                                                    : '#e59151'
                                                                : 'var(--border)',
                                                    }}
                                                />
                                            ))}
                                        </div>
                                        <span>
                                            References <code>{p.citations.join(' · ')}</code>
                                        </span>
                                    </div>
                                ))}
                        </div>
                    )}
                </Load>
            </section>
            <Load<Cohort> path="cohort">
                {(data) => (
                    <>
                        <div className="three">
                            {versions.map((v, i) => (
                                <section className="card stack h-full" key={v}>
                                    <h3>
                                        {versionName[v]} ·{' '}
                                        {['Passage roles', 'Paired context', 'Evidence roles'][i]}
                                    </h3>
                                    <div>
                                        <span className="value">{data.stats[v].unequal} / 60</span>
                                        <p>Unequal model medians</p>
                                    </div>
                                    <p>{changes[i]}</p>
                                    <code className="mt-auto">
                                        {data.stats[v].tokens.toLocaleString('en-US')} tokens ·{' '}
                                        {data.stats[v].seconds}s
                                    </code>
                                </section>
                            ))}
                        </div>
                        <div className="card stack">
                            <h2>Agreement can still hide a mistake</h2>
                            <p>
                                Both readers gave Team #129 a 2 for idea and pitch. They missed the
                                repeated work of investigating identical errors. With the revised
                                reader, both scored each area a 5. The same projects informed the
                                changes and the rerun. Human calibration is still pending.
                            </p>
                            <button className="link self-start" onClick={() => go(5)}>
                                Inspect the cohort →
                            </button>
                        </div>
                    </>
                )}
            </Load>
            <Next go={go} to={2}>
                Open the pilot
            </Next>
        </>
    )
}
