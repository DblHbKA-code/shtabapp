import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, tokens, TOKENS_CHANGED } from './api'

export interface Me {
  id: number
  username: string
  last_name: string
  first_name: string
  middle_name: string
  full_name: string
  phone: string
  faculty: string
  course: number | null
  photo: string | null
  must_change_password: boolean
  is_staff: boolean
  membership: {
    id: number
    squad_id: number
    squad_name: string
    position: string
    position_display: string
    is_command: boolean
  } | null
  hq_positions: { id: number; role: string; role_display: string; direction: string }[]
  permissions: {
    is_hq_leadership: boolean
    is_hq_staff: boolean
    commanded_squad_ids: number[]
    can_create_hq_events: boolean
    can_review_events: boolean
  }
}

/** Может ли пользователь управлять составом отряда. */
export function canManageSquad(user: Me | null, squadId: number): boolean {
  if (!user) return false
  return user.permissions.is_hq_leadership || user.permissions.commanded_squad_ids.includes(squadId)
}

interface AuthState {
  user: Me | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  reload: () => Promise<unknown>
}

const AuthContext = createContext<AuthState | null>(null)

const fetchMe = () => api<Me>('/auth/me/')

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  // Наличие токена храним в состоянии React, чтобы вход/выход сразу перерисовывали приложение
  const [hasToken, setHasToken] = useState(() => Boolean(tokens.access))

  useEffect(() => {
    const sync = () => {
      const present = Boolean(tokens.access)
      setHasToken(present)
      if (!present) queryClient.removeQueries({ queryKey: ['me'] })
    }
    window.addEventListener(TOKENS_CHANGED, sync)
    return () => window.removeEventListener(TOKENS_CHANGED, sync)
  }, [queryClient])

  const meQuery = useQuery({
    queryKey: ['me'],
    queryFn: fetchMe,
    enabled: hasToken,
    retry: false,
  })

  const login = useCallback(
    async (username: string, password: string) => {
      const data = await api<{ access: string; refresh: string }>('/auth/token/', {
        method: 'POST',
        body: { username, password },
        auth: false,
      })
      tokens.set(data.access, data.refresh)
      await queryClient.fetchQuery({ queryKey: ['me'], queryFn: fetchMe })
    },
    [queryClient],
  )

  const logout = useCallback(() => {
    tokens.clear()
    queryClient.clear()
  }, [queryClient])

  const value: AuthState = {
    user: hasToken ? (meQuery.data ?? null) : null,
    loading: hasToken && meQuery.isPending,
    login,
    logout,
    reload: meQuery.refetch,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth вызван вне AuthProvider')
  return ctx
}
