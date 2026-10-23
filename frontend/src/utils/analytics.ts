export interface AnalyticsEvent {
  name: string
  payload?: Record<string, any>
  timestamp: string
}

const eventHistory: AnalyticsEvent[] = []

export const analytics = {
  track(name: string, payload: Record<string, any> = {}) {
    const event: AnalyticsEvent = {
      name,
      payload,
      timestamp: new Date().toISOString(),
    }
    eventHistory.push(event)

    if (typeof window !== 'undefined') {
      console.log(
        `%c[Alfa-Analytics]%c ${name}`,
        'background: #EF3124; color: #FFFFFF; font-weight: 700; padding: 2px 6px; border-radius: 4px;',
        'color: #121213; font-weight: 600;',
        payload
      )
    }
    return event
  },

  getHistory(): readonly AnalyticsEvent[] {
    return eventHistory
  },
}
