import { useState } from 'react'
import type { FormEvent } from 'react'
import { useSearchParams } from 'react-router'

import type { BudgetStatus, Currency, Outlook } from '../api/client'
import { useBudgets, useSetDefaultBudget, useSetMonthBudget } from '../api/hooks'
import { formatMoney } from '../api/options'
import { AmountForm } from '../components/AmountForm'
import { Chevron } from '../components/Icon'
import { isMonthKey, monthKey, monthLabel, shiftMonth } from '../dates'

// Your wording. Before day 14 there's no sentence: the bar says enough.
const VERDICT: Record<Outlook, string | null> = {
  too_early: null,
  on_track: 'Expected to spend within budget',
  likely_over: "You're likely to overspend your budget",
  over: "You've exceeded your budget",
  under: 'You stayed within budget',
  upcoming: 'Planned',
}

// Bar colour per outlook: green within budget, yellow likely over, red over.
// The verdict text is always shown too, so colour is never the only signal.
const TONE: Record<Outlook, string> = {
  too_early: 'tone-ok',
  on_track: 'tone-ok',
  under: 'tone-ok',
  likely_over: 'tone-warn',
  over: 'tone-over',
  upcoming: 'tone-planned',
}

/** Your budget, on the Insights tab under the questions: one month's budgets
 * per currency, with month arrows. */
export function BudgetPage() {
  const [params, setParams] = useSearchParams()
  // Read the clock once when the page opens (keeps render pure).
  const [thisMonth] = useState(() => monthKey(new Date()))
  const month = isMonthKey(params.get('month')) ? params.get('month')! : thisMonth
  const budgets = useBudgets(month)

  if (budgets.isPending) return <p className="muted">Loading…</p>
  if (budgets.isError) return <p className="error">{budgets.error.message}</p>

  const data = budgets.data
  if (Object.keys(data.defaults).length === 0 && data.budgets.length === 0) {
    return <FirstSetup month={thisMonth} />
  }

  function go(by: number) {
    setParams({ month: shiftMonth(month, by) }, { replace: true })
  }

  return (
    <section className="budget" aria-label="Budget">
      <div className="month-nav">
        <button
          type="button"
          className="secondary icon-button"
          aria-label={`Previous month, ${monthLabel(shiftMonth(month, -1))}`}
          onClick={() => go(-1)}
        >
          <Chevron direction="left" />
        </button>
        <h2 className="month-title">{monthLabel(month)}</h2>
        <button
          type="button"
          className="secondary icon-button"
          aria-label={`Next month, ${monthLabel(shiftMonth(month, 1))}`}
          onClick={() => go(1)}
        >
          <Chevron direction="right" />
        </button>
      </div>

      {data.budgets.length === 0 ? (
        <p className="empty">No budget for {monthLabel(month)}.</p>
      ) : (
        data.budgets.map((b) => (
          <BudgetCard
            key={b.currency}
            month={month}
            budget={b}
            canChange={month >= thisMonth}
            // This month, still on your usual amount: ask once, inside the card.
            askToKeep={month === thisMonth && b.source === 'default'}
          />
        ))
      )}
    </section>
  )
}

/** First visit: nothing set yet. Saves your usual amounts AND this month's. */
function FirstSetup({ month }: { month: string }) {
  const [gbp, setGbp] = useState('')
  const [myr, setMyr] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const setDefault = useSetDefaultBudget()
  const setMonth = useSetMonthBudget()

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const amounts: [Currency, string][] = [['GBP', gbp]]
      if (myr.trim()) amounts.push(['MYR', myr])
      for (const [currency, amount] of amounts) {
        await setDefault.mutateAsync({ currency, amount: amount.trim() })
        // You've just typed this month's amount, so the month prompt needn't ask again.
        await setMonth.mutateAsync({ month, currency, amount: amount.trim() })
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong')
      setBusy(false)
    }
  }

  return (
    <form className="auth-page budget-setup" onSubmit={handleSubmit}>
      <h2>Set your monthly budget</h2>
      <p className="muted">
        This is your usual amount. Each month you can keep it or set a different one.
      </p>
      <label>
        GBP (£)
        <input
          inputMode="decimal"
          required
          placeholder="800"
          value={gbp}
          onChange={(e) => setGbp(e.target.value)}
        />
      </label>
      <label>
        MYR (RM) <span className="hint">(optional)</span>
        <input inputMode="decimal" placeholder="500" value={myr} onChange={(e) => setMyr(e.target.value)} />
      </label>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy}>
        {busy ? 'Saving…' : 'Save budget'}
      </button>
    </form>
  )
}

/** One currency: "£620 of £800" with Edit, the coloured bar, and your verdict. */
function BudgetCard({
  month,
  budget,
  canChange,
  askToKeep,
}: {
  month: string
  budget: BudgetStatus
  canChange: boolean
  askToKeep: boolean
}) {
  const [changing, setChanging] = useState(false)
  const setMonth = useSetMonthBudget()
  const verdict = VERDICT[budget.outlook]
  const spent = formatMoney(budget.spent, budget.currency)
  const total = formatMoney(budget.amount, budget.currency)
  // Only for drawing the bar's width - money maths stays on the server, in Decimal.
  const fill = Math.min(Number(budget.spent) / Number(budget.amount), 1)

  return (
    <div className="card budget-card">
      {/* One small Edit beside the numbers it changes (your usual amounts are in Settings). */}
      <div className="budget-numbers">
        <span>
          <strong>{spent}</strong> of {total}
          {budget.source === 'default' && !askToKeep && <span className="hint"> · usual amount</span>}
        </span>
        {canChange && !changing && !askToKeep && (
          <button
            type="button"
            className="secondary small"
            aria-label={`Edit ${budget.currency} budget for ${monthLabel(month)}`}
            onClick={() => setChanging(true)}
          >
            Edit
          </button>
        )}
      </div>
      <div className={`budget-bar ${TONE[budget.outlook]}`} role="img" aria-label={`${spent} of ${total} spent`}>
        <div className="budget-fill" style={{ transform: `scaleX(${fill})` }} />
      </div>
      {verdict && <p className={`budget-verdict ${TONE[budget.outlook]}`}>{verdict}</p>}

      {/* Once a month: keep the usual amount in one tap, or type this month's. */}
      {askToKeep && !changing && (
        <div className="budget-keep">
          <span className="hint">Using your usual {total} this month</span>
          <span className="budget-keep-actions">
            <button
              type="button"
              className="small"
              disabled={setMonth.isPending}
              onClick={() =>
                setMonth.mutate({ month, currency: budget.currency, amount: budget.amount })
              }
            >
              Keep
            </button>
            <button type="button" className="secondary small" onClick={() => setChanging(true)}>
              Change
            </button>
          </span>
        </div>
      )}

      {canChange && changing && (
        <AmountForm
          currency={budget.currency}
          initial={budget.amount}
          submitLabel="Save"
          onCancel={() => setChanging(false)}
          onSubmit={async (amount) => {
            await setMonth.mutateAsync({ month, currency: budget.currency, amount })
            setChanging(false)
          }}
        />
      )}
    </div>
  )
}
