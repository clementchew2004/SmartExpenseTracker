import { useState } from 'react'
import { useSearchParams } from 'react-router'

import { AskChat } from '../components/AskChat'
import { ErrorBoundary } from '../components/ErrorBoundary'
import { TrendCharts } from '../components/TrendCharts'
import { isMonthKey, monthKey } from '../dates'
import type { AskChat as Chat } from '../useAskChat'
import { BudgetPage } from './BudgetPage'

/** The Insights tab: ask a question first, then your budget, then the graphs
 * for the six months ending at the month its arrows show. The chat's answers
 * live in App, so they're still here after visiting another tab. */
export function InsightsPage({ chat }: { chat: Chat }) {
  const [params] = useSearchParams()
  // Read the clock once when the page opens (keeps render pure).
  const [thisMonth] = useState(() => monthKey(new Date()))
  const month = isMonthKey(params.get('month')) ? params.get('month')! : thisMonth

  return (
    <>
      <h1>How you're doing</h1>
      <ErrorBoundary name="chat">
        <AskChat chat={chat} />
      </ErrorBoundary>
      <ErrorBoundary name="budget">
        <BudgetPage />
      </ErrorBoundary>
      <ErrorBoundary name="graphs">
        <TrendCharts month={month} />
      </ErrorBoundary>
    </>
  )
}
