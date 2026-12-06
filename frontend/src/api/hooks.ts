import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import type { Category, ExpenseFilters, ExpenseUpdate } from './client'
import {
  createExpense,
  createRepeat,
  deleteRepeat,
  listDueReminders,
  listRepeats,
  saveReminder,
  skipReminder,
  updateRepeat,
  deleteExpense,
  deleteDefaultBudget,
  getBudgets,
  getExpense,
  getMe,
  updateMe,
  getMonthlyStats,
  getDailyStats,
  getSpendingTrend,
  getBudgetPace,
  getCategoryChanges,
  getWeeklyInsights,
  listExpenses,
  parseReceipt,
  parseText,
  setDefaultBudget,
  setMonthBudget,
  updateExpense,
} from './client'
import type { Currency, ExpenseCreate, RepeatUpdate } from './client'

/** This month's totals per currency and category (server state, cached by TanStack Query). */
export function useMonthlyStats(month: string) {
  return useQuery({
    queryKey: ['stats', 'monthly', month],
    queryFn: () => getMonthlyStats(month),
  })
}

/** The Expenses list's day and month totals (summed by SQL). Keyed under 'stats'
 * so any expense change refreshes them with the list. */
export function useDailyStats(month: string, category?: Category) {
  return useQuery({
    queryKey: ['stats', 'daily', month, category ?? null],
    queryFn: () => getDailyStats(month, category),
  })
}

/** Expenses for a date range (and optional category), newest first. */
export function useExpenses(filters: ExpenseFilters) {
  return useQuery({
    queryKey: ['expenses', filters],
    queryFn: () => listExpenses(filters),
  })
}

export function useExpense(id: number) {
  return useQuery({
    queryKey: ['expenses', 'one', id],
    queryFn: () => getExpense(id),
  })
}

/** The logged-in user (email, default currency). */
export function useMe() {
  return useQuery({ queryKey: ['me'], queryFn: getMe })
}

export function useUpdateMe() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateMe,
    onSuccess: (me) => queryClient.setQueryData(['me'], me),
  })
}

/** Sentence -> parsed expenses. Saves nothing. */
export function useParseText() {
  return useMutation({ mutationFn: parseText })
}

/** Receipt photo -> one parsed expense. Saves nothing. */
export function useParseReceipt() {
  return useMutation({ mutationFn: parseReceipt })
}

/** The month's weekly summaries (numbers from SQL, sentences from the AI). */
export function useWeeklyInsights(month: string) {
  return useQuery({
    queryKey: ['insights', 'weekly', month],
    queryFn: () => getWeeklyInsights(month),
  })
}

/** Six months of spending per currency, with budgets (Insights graphs). Its key
 * starts with 'stats', so any expense change refreshes it with the donut. */
export function useSpendingTrend(month: string) {
  return useQuery({
    queryKey: ['stats', 'trend', month],
    queryFn: () => getSpendingTrend(month),
  })
}

/** Budget pace graph. Keyed under 'stats' so expense changes refresh it too. */
export function useBudgetPace(month: string) {
  return useQuery({
    queryKey: ['stats', 'pace', month],
    queryFn: () => getBudgetPace(month),
  })
}

/** Changes vs usual graph. Keyed under 'stats' so expense changes refresh it too. */
export function useCategoryChanges(month: string) {
  return useQuery({
    queryKey: ['stats', 'changes', month],
    queryFn: () => getCategoryChanges(month),
  })
}

/** After any change, refetch everything built from expenses: the list and the chart. */
function useRefreshAfterChange() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ['expenses'] }),
      queryClient.invalidateQueries({ queryKey: ['stats'] }),
      // "Spent" in the budget comes from expenses too, so the bar moves on save.
      queryClient.invalidateQueries({ queryKey: ['budgets'] }),
      // A week's numbers changed, so the server rewrites that week's summary.
      queryClient.invalidateQueries({ queryKey: ['insights'] }),
    ])
}

/** Save one confirmed expense. */
export function useCreateExpense() {
  const refresh = useRefreshAfterChange()
  return useMutation({ mutationFn: createExpense, onSuccess: refresh })
}

export function useUpdateExpense() {
  const refresh = useRefreshAfterChange()
  return useMutation({
    mutationFn: ({ id, changes }: { id: number; changes: ExpenseUpdate }) =>
      updateExpense(id, changes),
    onSuccess: refresh,
  })
}

export function useDeleteExpense() {
  const refresh = useRefreshAfterChange()
  return useMutation({ mutationFn: deleteExpense, onSuccess: refresh })
}

/** A month's budgets per currency, with spent and the outlook (all computed by the API). */
export function useBudgets(month: string) {
  return useQuery({
    queryKey: ['budgets', month],
    queryFn: () => getBudgets(month),
  })
}

/** Any budget change: refetch every month, since a usual amount affects them all. */
function useRefreshBudgets() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ['budgets'] }),
      // The graphs' budget lines come from the same amounts.
      queryClient.invalidateQueries({ queryKey: ['stats', 'trend'] }),
      queryClient.invalidateQueries({ queryKey: ['stats', 'pace'] }),
    ])
}

export function useSetDefaultBudget() {
  const refresh = useRefreshBudgets()
  return useMutation({
    mutationFn: ({ currency, amount }: { currency: Currency; amount: string }) =>
      setDefaultBudget(currency, amount),
    onSuccess: refresh,
  })
}

export function useDeleteDefaultBudget() {
  const refresh = useRefreshBudgets()
  return useMutation({ mutationFn: deleteDefaultBudget, onSuccess: refresh })
}

export function useSetMonthBudget() {
  const refresh = useRefreshBudgets()
  return useMutation({
    mutationFn: ({ month, currency, amount }: { month: string; currency: Currency; amount: string }) =>
      setMonthBudget(month, currency, amount),
    onSuccess: refresh,
  })
}

/** Repeats for Settings. */
export function useRepeats() {
  return useQuery({ queryKey: ['repeats', 'all'], queryFn: listRepeats })
}

/** Reminder cards for the Add page. */
export function useDueReminders() {
  return useQuery({ queryKey: ['repeats', 'due'], queryFn: listDueReminders })
}

function useRefreshRepeats() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ['repeats'] })
}

export function useCreateRepeat() {
  const refresh = useRefreshRepeats()
  return useMutation({ mutationFn: createRepeat, onSuccess: refresh })
}

/** Saving a reminder adds an expense, so the list, chart and budget refresh too. */
export function useSaveReminder() {
  const refreshExpenses = useRefreshAfterChange()
  const refreshRepeats = useRefreshRepeats()
  return useMutation({
    mutationFn: ({
      repeatId,
      dueDate,
      expense,
    }: {
      repeatId: number
      dueDate: string
      expense: ExpenseCreate
    }) => saveReminder(repeatId, dueDate, expense),
    onSuccess: () => Promise.all([refreshExpenses(), refreshRepeats()]),
  })
}

export function useSkipReminder() {
  const refresh = useRefreshRepeats()
  return useMutation({
    mutationFn: ({ repeatId, dueDate }: { repeatId: number; dueDate: string }) =>
      skipReminder(repeatId, dueDate),
    onSuccess: refresh,
  })
}

export function useUpdateRepeat() {
  const refresh = useRefreshRepeats()
  return useMutation({
    mutationFn: ({ id, changes }: { id: number; changes: RepeatUpdate }) =>
      updateRepeat(id, changes),
    onSuccess: refresh,
  })
}

export function useDeleteRepeat() {
  const refresh = useRefreshRepeats()
  return useMutation({ mutationFn: deleteRepeat, onSuccess: refresh })
}
