import { Suspense, lazy, useEffect, useRef, useState } from 'react'
import {
    ArrowUpRight,
    BookOpen,
    ChartNoAxesColumn,
    ChevronLeft,
    ChevronRight,
    ClipboardCheck,
    FileText,
    GitBranch,
    Github,
    LayoutGrid,
    Menu,
    Moon,
    NotebookPen,
    PanelLeft,
    Play,
    Scale,
    ShieldCheck,
    SlidersHorizontal,
    Sun,
    X,
} from 'lucide-react'
import Overview from './pages/Overview'
const Evolution = lazy(() => import('./pages/Evolution'))
const PilotCase = lazy(() => import('./pages/PilotCase'))
const Sandbox = lazy(() => import('./pages/Sandbox'))
const Security = lazy(() => import('./pages/Security'))
const CohortPage = lazy(() => import('./pages/Cohort'))
const JudgeLab = lazy(() => import('./pages/JudgeLab'))
const Verification = lazy(() => import('./pages/Verification'))

const pages = [
    {
        name: 'Overview',
        path: '/',
        icon: LayoutGrid,
        view: Overview,
        section: 'Story',
        note: 'Start with the mean of 3. Ask what it conceals, then follow the two scores into the average. All results here come from synthetic trials.',
    },
    {
        name: 'Model evolution',
        path: '/evolution',
        icon: GitBranch,
        view: Evolution,
        note: 'Switch to blank text and reverse the order. The model outputs stayed fixed. Show how roles and independent observations replaced direct score generation.',
    },
    {
        name: 'Pilot case',
        path: '/pilot',
        icon: BookOpen,
        view: PilotCase,
        note: 'Play the final four seconds and inspect the transcription error. Compare the booking log with the claim about a million simultaneous requests.',
    },
    {
        name: 'Scoring sandbox',
        path: '/sandbox',
        icon: SlidersHorizontal,
        view: Sandbox,
        section: 'Interactive labs',
        note: 'Remove a needed role, then restore it. Add a baseline, replication and limit. The score changes while eligibility remains on hold.',
    },
    {
        name: 'Security lab',
        path: '/security',
        icon: ShieldCheck,
        view: Security,
        note: 'Try an encoded instruction. Next, change a single character in the log copy. The verifier stops at the first broken record.',
    },
    {
        name: 'Cohort analysis',
        path: '/cohort',
        icon: ChartNoAxesColumn,
        view: CohortPage,
        note: 'Sweep the threshold. Open Team #129 to show how two readers can agree on the same mistake. A rerun of the same projects cannot measure generalization.',
    },
    {
        name: 'Judge & WS8',
        path: '/judge',
        icon: Scale,
        view: JudgeLab,
        note: 'Explain why judges must lock observations before seeing AI results. Use only the illustrative math example. No official ballots are available.',
    },
    {
        name: 'Verification',
        path: '/verification',
        icon: ClipboardCheck,
        view: Verification,
        section: 'Readiness',
        note: 'Close on HOLD. Show the pending gold data, independent bias review, organizer decisions and event integration still required.',
    },
]
const normalizePath = (path: string) => path.replace(/\/+$/, '') || '/'
const current = () => pages.findIndex((p) => p.path === normalizePath(location.pathname))
export default function App() {
    const [index, setIndex] = useState(current)
    const [dark, setDark] = useState(() => localStorage.getItem('kairos-theme') === 'dark')
    const [compact, setCompact] = useState(false)
    const [drawer, setDrawer] = useState(false)
    const [present, setPresent] = useState(false)
    const [notes, setNotes] = useState(false)
    const main = useRef<HTMLElement>(null)
    const menu = useRef<HTMLButtonElement>(null)
    const side = useRef<HTMLElement>(null)
    const page = pages[index]
    function go(i: number) {
        if (!pages[i]) return
        if (i !== index) history.pushState({}, '', pages[i].path)
        setIndex(i)
        setDrawer(false)
        window.scrollTo(0, 0)
        main.current?.focus()
    }
    useEffect(() => {
        document.documentElement.dataset.theme = dark ? 'dark' : 'light'
        localStorage.setItem('kairos-theme', dark ? 'dark' : 'light')
    }, [dark])
    useEffect(() => {
        document.title = (page?.name ?? 'Page unavailable') + ' · Kairos'
        if (drawer) side.current?.querySelector('button')?.focus()
        function keyboard(e: KeyboardEvent) {
            if (e.key === 'Escape') {
                if (drawer) {
                    setDrawer(false)
                    menu.current?.focus()
                } else if (notes) setNotes(false)
                else setPresent(false)
                return
            }
            if (
                e.ctrlKey ||
                e.altKey ||
                e.metaKey ||
                drawer ||
                (e.target as HTMLElement).closest(
                    'input,textarea,select,audio,dialog,[contenteditable]',
                )
            )
                return
            if (e.key === 'ArrowLeft') go(index - 1)
            if (e.key === 'ArrowRight') go(index + 1)
            if (e.key.toLowerCase() === 'n' && present) setNotes((v) => !v)
        }
        const pop = () => {
            setIndex(current())
            setDrawer(false)
        }
        const desktop = window.matchMedia('(min-width:1021px)')
        const closeDrawer = () => setDrawer(false)
        desktop.addEventListener('change', closeDrawer)
        window.addEventListener('popstate', pop)
        window.addEventListener('keydown', keyboard)
        return () => {
            desktop.removeEventListener('change', closeDrawer)
            window.removeEventListener('popstate', pop)
            window.removeEventListener('keydown', keyboard)
        }
    }, [index, drawer, notes, present])
    return (
        <div
            className={[
                'shell',
                compact ? 'compact' : '',
                drawer ? 'drawer' : '',
                present ? 'present' : '',
            ].join(' ')}
        >
            <a className="skip" href="#content">
                Skip to content
            </a>
            {drawer && (
                <button
                    aria-label="Close menu"
                    className="backdrop"
                    onClick={() => setDrawer(false)}
                />
            )}
            <aside ref={side}>
                <div className="brand">
                    <img src="/mark.svg" alt="" />
                    Kairos
                    <button
                        className="icon mobile ml-auto"
                        aria-label="Close navigation"
                        onClick={() => {
                            setDrawer(false)
                            menu.current?.focus()
                        }}
                    >
                        <X />
                    </button>
                </div>
                <nav aria-label="Chapters">
                    {pages.map(({ name, section, icon: Icon, path }, i) => (
                        <div key={path}>
                            {section && <div className="navlabel">{section}</div>}
                            <a
                                href={path}
                                onClick={(e) => {
                                    if (!e.ctrlKey && !e.metaKey) {
                                        e.preventDefault()
                                        go(i)
                                    }
                                }}
                                aria-current={index === i ? 'page' : undefined}
                            >
                                <Icon />
                                {name}
                            </a>
                        </div>
                    ))}
                </nav>
                <div className="resources">
                    <a href="/demo/Kairos_Scoring_Review.pdf" target="_blank" rel="noreferrer">
                        <FileText />
                        Review brief
                        <ArrowUpRight />
                    </a>
                    <a href="https://github.com/Fazil29IND/Kairos" target="_blank" rel="noreferrer">
                        <Github />
                        Repository
                        <ArrowUpRight />
                    </a>
                </div>
            </aside>
            <div className="workspace" inert={drawer}>
                <header>
                    {!present ? (
                        <>
                            <button
                                aria-label="Toggle sidebar"
                                className="icon desktop"
                                onClick={() => setCompact((x) => !x)}
                            >
                                <PanelLeft />
                            </button>
                            <button
                                aria-label="Open navigation"
                                className="icon mobile"
                                ref={menu}
                                onClick={() => setDrawer(true)}
                            >
                                <Menu />
                            </button>
                            <img className="mobile-mark" src="/mark.svg" alt="Kairos" />
                            <div className="crumb">
                                <span>Explorer</span>
                                <ChevronRight />
                                {page?.name}
                            </div>
                        </>
                    ) : (
                        <div className="brand">
                            <img src="/mark.svg" alt="" />
                            Kairos
                        </div>
                    )}
                    <div className="hold">
                        <i />
                        HOLD <span>· Advisory only</span>
                    </div>
                    <button
                        className="icon theme"
                        aria-label={dark ? 'Light theme' : 'Dark theme'}
                        onClick={() => setDark(!dark)}
                    >
                        {dark ? <Sun /> : <Moon />}
                    </button>
                    <button
                        className="btn primary"
                        onClick={() => {
                            setPresent(!present)
                            setNotes(false)
                        }}
                    >
                        {present ? (
                            <>
                                <X />
                                Exit
                            </>
                        ) : (
                            <>
                                <Play size={15} fill="currentColor" />
                                Present
                            </>
                        )}
                    </button>
                </header>
                <main ref={main} id="content" tabIndex={-1}>
                    {page ? (
                        <Suspense fallback={<div className="card">Loading chapter…</div>}>
                            <page.view go={go} />
                        </Suspense>
                    ) : (
                        <div className="card">
                            <h1>Page unavailable</h1>
                            <button className="btn" onClick={() => go(0)}>
                                Return to overview
                            </button>
                        </div>
                    )}
                </main>
                {present && page && (
                    <footer>
                        {notes && (
                            <div className="notes">
                                <b>Speaker notes</b>
                                <p>{page.note}</p>
                            </div>
                        )}
                        <button
                            className="btn"
                            aria-pressed={notes}
                            onClick={() => setNotes(!notes)}
                        >
                            <NotebookPen />
                            Notes <kbd>N</kbd>
                        </button>
                        <span className="ml-auto">
                            {index + 1} / 8 <b className="desktop">{page.name}</b>
                        </span>
                        <button
                            className="icon"
                            aria-label="Previous chapter"
                            disabled={!index}
                            onClick={() => go(index - 1)}
                        >
                            <ChevronLeft />
                        </button>
                        <button
                            className="icon"
                            aria-label="Next chapter"
                            disabled={index === 7}
                            onClick={() => go(index + 1)}
                        >
                            <ChevronRight />
                        </button>
                    </footer>
                )}
            </div>
        </div>
    )
}
