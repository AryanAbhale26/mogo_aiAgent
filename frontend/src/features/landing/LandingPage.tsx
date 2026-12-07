import { HeroSection } from './HeroSection'
import { SiteLayout } from './SiteLayout'
import { StatisticsFooter } from './StatisticsFooter'

export function LandingPage() {
  return (
    <SiteLayout fit>
      <HeroSection />
      <StatisticsFooter />
    </SiteLayout>
  )
}
