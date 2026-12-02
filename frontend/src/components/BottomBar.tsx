import { Box, Group } from '@mantine/core'
import type { ReactNode } from 'react'

/** Высота нижней навигации (Layout): 56 + safe-area. Закреплённые панели лежат над ней. */
const NAV = 'calc(56px + env(safe-area-inset-bottom))'

/**
 * Закреплённая панель главного действия страницы, только на телефоне (до sm), над нижней навигацией.
 * Рядом ставит пустой отступ, чтобы последний элемент страницы не оказался под панелью.
 */
export function BottomBar({ children }: { children: ReactNode }) {
  return (
    <>
      <Box hiddenFrom="sm" h={72} aria-hidden="true" />
      <Box
        hiddenFrom="sm"
        style={{
          position: 'fixed',
          left: 0,
          right: 0,
          bottom: NAV,
          zIndex: 150,
          padding: '8px 16px',
          background: 'var(--mantine-color-body)',
          borderTop: '1px solid var(--mantine-color-default-border)',
        }}
      >
        <Group gap="xs" wrap="nowrap" grow>
          {children}
        </Group>
      </Box>
    </>
  )
}

/** Плавающая кнопка справа внизу над навигацией, только на телефоне. */
export function Fab({ children }: { children: ReactNode }) {
  return (
    <>
    <Box hiddenFrom="sm" h={72} aria-hidden="true" />
    <Box
      hiddenFrom="sm"
      style={{ position: 'fixed', right: 16, bottom: `calc(${NAV} + 16px)`, zIndex: 150 }}
    >
      {children}
    </Box>
    </>
  )
}
