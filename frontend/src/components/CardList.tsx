import { Paper, Stack, type PaperProps } from '@mantine/core'
import type { ReactNode } from 'react'

/** Список карточек вместо таблицы на телефоне (до sm). Таблицу рядом ставят с visibleFrom="sm". */
export function CardList({ children }: { children: ReactNode }) {
  return (
    <Stack gap="xs" hiddenFrom="sm">
      {children}
    </Stack>
  )
}

export function ListCard({ children, ...props }: { children: ReactNode } & PaperProps) {
  return (
    <Paper withBorder p="sm" {...props}>
      {children}
    </Paper>
  )
}
