import type { ReactNode } from 'react'
import { ArrowRight, RefreshCw } from 'lucide-react'
import { useRequest } from '../api/client'

export function Load<T>({
    path,
    body,
    children,
}: {
    path: string
    body?: unknown
    children: (data: T) => ReactNode
}) {
    const { data, error, retry } = useRequest<T>(path, body)
    if (data !== undefined) return children(data)
    return (
        <div className="card flex items-center gap-4" role="status">
            {error ?? 'Loading evidence…'}
            {error && (
                <button className="btn" onClick={retry}>
                    <RefreshCw /> Retry
                </button>
            )}
        </div>
    )
}
export function Title({
    label,
    title,
    children,
}: {
    label: string
    title: string
    children: ReactNode
}) {
    return (
        <div className="title">
            <div className="eyebrow">{label}</div>
            <h1>{title}</h1>
            <p>{children}</p>
        </div>
    )
}
export function Tabs<T extends string>({
    items,
    value,
    onChange,
    label,
}: {
    items: readonly T[]
    value: T
    onChange: (v: T) => void
    label: string
}) {
    return (
        <div className="tabs" role="group" aria-label={label}>
            {items.map((i) => (
                <button key={i} aria-pressed={value === i} onClick={() => onChange(i)}>
                    {i}
                </button>
            ))}
        </div>
    )
}
export function Tag({ warn, children }: { warn?: boolean; children: ReactNode }) {
    return <span className={'tag' + (warn ? ' warn' : '')}>{children}</span>
}
export function Next({
    go,
    to,
    children,
}: {
    go: (n: number) => void
    to: number
    children: ReactNode
}) {
    return (
        <div className="flex justify-end">
            <button className="btn primary" onClick={() => go(to)}>
                {children} <ArrowRight />
            </button>
        </div>
    )
}
export function Alert({ children }: { children: ReactNode }) {
    return (
        <div className="notice" role="status">
            {children}
        </div>
    )
}
