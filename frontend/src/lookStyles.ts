// Как выглядят элементы персонализации: фоны и рамки профиля.
// Ключи совпадают со значениями (value) в каталоге на бэкенде.
import type { CSSProperties } from 'react'

export const BACKGROUNDS: Record<string, string> = {
  plain: 'var(--mantine-color-body)',
  taiga: 'linear-gradient(160deg, #0b3d2e 0%, #1b5e43 55%, #2d6a4f 100%)',
  construction:
    'repeating-linear-gradient(135deg, rgba(0,0,0,.08) 0 14px, transparent 14px 28px), linear-gradient(160deg, #f7b733 0%, #fc4a1a 100%)',
  field: 'linear-gradient(180deg, #8ec5fc 0%, #e0c3fc 35%, #f9d976 60%, #c9a227 100%)',
  campfire: 'radial-gradient(circle at 50% 110%, #f12711 0%, #f5af19 18%, #24243e 55%, #0f0c29 100%)',
  // пасхалка администратора
  matrix:
    'repeating-linear-gradient(90deg, rgba(0,255,70,.12) 0 2px, transparent 2px 14px), linear-gradient(180deg, #000 0%, #002b0f 100%)',
}

/** Радужное имя (пасхалка администратора) - градиентный текст. */
export const RAINBOW_TEXT = {
  background: 'linear-gradient(90deg, #ff3b30, #ff9500, #ffcc00, #34c759, #007aff, #af52de)',
  WebkitBackgroundClip: 'text',
  backgroundClip: 'text',
  color: 'transparent',
} as const

export const FRAMES: Record<string, string> = {
  none: 'transparent',
  bronze: '#cd7f32',
  silver: '#c0c7d0',
  gold: '#d4af37',
  admin: '#9b5de5', // пасхалка администратора
}

/** Фон и рамка карточки профиля. */
export function profileCardStyle(background: string, frame: string): CSSProperties {
  const border = FRAMES[frame] ?? 'transparent'
  return {
    background: BACKGROUNDS[background] ?? BACKGROUNDS.plain,
    border: border === 'transparent' ? undefined : `3px solid ${border}`,
    boxShadow: border === 'transparent' ? undefined : `0 0 0 2px rgba(0,0,0,.15), 0 0 18px ${border}66`,
  }
}

/** На тёмных фонах текст белый. */
export function isDarkBackground(background: string) {
  return ['taiga', 'campfire', 'construction', 'matrix'].includes(background)
}
