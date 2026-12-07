import { Link } from 'react-router'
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
          <Link to={user ? '/portal' : '/login'} state={{ from: '/portal' }} className="cta">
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
      title="Mogo Copilot"
      lead="An IT support assistant that answers from your company's own knowledge first and shows where every answer came from."
      points={[
        {
          title: 'Company knowledge first',
          text: 'Mogo searches the internal knowledge base, grades what it finds and retries with a better search before giving up.',
        },
        {
          title: 'The web only when needed',
          text: 'If the company documents are not enough, Mogo searches the web, with private details removed from the search.',
        },
        {
          title: 'Fact-checked, with sources',
          text: 'Every answer is checked against its evidence and lists the documents or pages it used.',
        },
        {
          title: 'Two roles',
          text: 'Employees ask questions and keep their chat history. Admins also manage accounts and review the audit log.',
        },
      ]}
    />
  )
}

export function CaseStudiesPage() {
  return (
    <PublicPage
      title="Common Fixes"
      lead="Typical problems employees bring to Mogo, and how it finds the answer."
      points={[
        {
          title: 'VPN connects, but internal sites will not load',
          text: 'Mogo looks for the network troubleshooting guide in the knowledge base and walks through the steps it contains.',
        },
        {
          title: 'Resetting a company password',
          text: 'Answered from internal policy documents, with a link back to the exact source.',
        },
        {
          title: 'Outlook keeps asking for a password',
          text: 'If internal documents do not cover it, Mogo falls back to vendor guidance on the web and labels it as such.',
        },
      ]}
    />
  )
}

export function ContactPage() {
  return (
    <PublicPage
      title="Get Access"
      lead="Mogo accounts are created by your company's IT administrators. There is no public sign-up."
      points={[
        {
          title: 'New to Mogo?',
          text: 'Ask your IT administrator to create an account for you. You will get an email address and password to sign in with.',
        },
        {
          title: 'Account deactivated?',
          text: 'Only an administrator can turn an account back on. Contact your IT team.',
        },
      ]}
    />
  )
}
