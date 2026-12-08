import { Link } from 'react-router'
import { homeFor } from '../../auth/home'
import { useAuth } from '../../auth/useAuth'
import { SiteLayout } from './SiteLayout'

const delay = (d: string) => ({ '--d': d }) as React.CSSProperties

interface Point {
  title: string
  text: string
}

function PublicPage({ title, lead, points }: { title: string; lead: string; points: Point[] }) {
  const { user } = useAuth()
  return (
    <SiteLayout>
      <main className="page-main site-content">
        <h1 className="page-title anim" style={delay('0.1s')}>
          {title}
        </h1>
        <p className="hero-desc anim" style={delay('0.2s')}>
          {lead}
        </p>
        <dl className="page-points anim" style={delay('0.3s')}>
          {points.map((p) => (
            <div key={p.title}>
              <dt>{p.title}</dt>
              <dd>{p.text}</dd>
            </div>
          ))}
        </dl>
        <div className="cta-wrap anim-pulse" style={delay('0.4s')}>
          <Link to={!user ? '/login' : homeFor(user.role)} className="cta">
            {user ? 'Open Mogo' : 'Sign in'}
          </Link>
        </div>
      </main>
    </SiteLayout>
  )
}

export function ProductPage() {
  return (
    <PublicPage
      title="Your Company's Own AI"
      lead="Mogo is a private AI assistant that learns from your company's documents and answers your team's questions with sources they can check."
      points={[
        {
          title: 'Answers from your knowledge, not guesses',
          text: 'Mogo searches your own knowledge base first, grades what it finds and searches again with a better query before it answers.',
        },
        {
          title: 'Every answer shows its sources',
          text: 'Each reply is fact-checked against the evidence and lists the exact documents or pages it came from.',
        },
        {
          title: 'The web only as a backup',
          text: 'When your documents do not cover a question, Mogo can search the web, with private details removed first, and says so clearly.',
        },
        {
          title: 'Built for teams',
          text: 'Admins create accounts and choose who is an admin or an employee. Chat history is private to each person and every sign-in and change is recorded in an audit log.',
        },
      ]}
    />
  )
}

export function CaseStudiesPage() {
  return (
    <PublicPage
      title="One Assistant, Any Team"
      lead="Give Mogo your documents and it becomes an expert on your business. A few ways companies use it."
      points={[
        {
          title: 'IT help desk',
          text: 'Employees fix VPN, password and email problems themselves using your own troubleshooting guides.',
        },
        {
          title: 'HR and policies',
          text: 'Instant, cited answers about leave, benefits, expenses and the employee handbook.',
        },
        {
          title: 'Customer support',
          text: 'Agents find the right answer in product manuals and past solutions in seconds instead of searching folders.',
        },
        {
          title: 'Onboarding and training',
          text: 'New hires ask questions about processes and tools at any hour instead of waiting for a colleague.',
        },
      ]}
    />
  )
}

export function ContactPage() {
  return (
    <PublicPage
      title="Bring Mogo To Your Team"
      lead="Every company gets its own private Mogo, set up around its documents and its people."
      points={[
        {
          title: '1. Set up your workspace',
          text: 'Your company gets its own Mogo with a first admin account.',
        },
        {
          title: '2. Add your knowledge',
          text: 'Your documents go into your private knowledge base, so answers come from your own content.',
        },
        {
          title: '3. Invite your team',
          text: 'Admins create employee accounts. There is no public sign-up, so only people you add can get in.',
        },
        {
          title: 'Already a customer?',
          text: 'Sign in with the account your company administrator gave you.',
        },
      ]}
    />
  )
}
