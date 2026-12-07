// Copy and settings for the public pages, kept apart from the components that draw them.

export const VIDEO_URL =
  'https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260809_012548_ef22562c-c0ae-4816-ad9d-f8922af4e6a7.mp4'

// Served from public/assets/logo.webp
export const LOGO_SRC = '/assets/logo.webp'

export interface NavItem {
  label: string
  to: string
}

export const NAV_ITEMS: NavItem[] = [
  { label: 'Home', to: '/' },
  { label: 'Product', to: '/product' },
  { label: 'Case Studies', to: '/case-studies' },
  { label: 'Contact', to: '/contact' },
]

export const TRUST_ICONS = ['fa-microsoft', 'fa-amazon', 'fa-google'] as const

export interface Statistic {
  icon: string
  target: number
  suffix: string
  decimals: number
  label: string
}

export const STATISTICS: Statistic[] = [
  { icon: '<', target: 120, suffix: 'ms', decimals: 0, label: 'Inference Time' },
  { icon: '%', target: 99.99, suffix: '%', decimals: 2, label: 'Platform Uptime' },
  { icon: '*', target: 24, suffix: '/7', decimals: 0, label: 'Autonomous Runtime' },
  { icon: '#', target: 2.4, suffix: 'M', decimals: 1, label: 'Context Windows' },
]

// Stagger for each statistic's entrance, in seconds.
export const STAT_DELAYS = [0.5, 0.58, 0.66, 0.74]
