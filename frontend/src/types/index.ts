export type Scenario = 'gap' | 'growth' | 'stable'
export type Tab = 'radar' | 'solutions' | 'application' | 'conveyor' | 'feed' | 'profile'
export type Horizon = 30 | 60 | 90
export type StressLevel = 0 | -10 | -20

export interface PaymentItem {
  id: string
  name: string
  subtitle: string
  date: string
  rawDate?: string
  amount: number
  type: 'income' | 'expense'
  category?: string
  canSplit?: boolean
  canFactor?: boolean
  isSplit?: boolean
  isFactored?: boolean
  isDeficitPeak?: boolean
}

export interface FeedEvent {
  id: string
  title: string
  desc: string
  amount?: string
  dateText: string
  timeText: string
  categories: string[]
  productCost?: string
}
