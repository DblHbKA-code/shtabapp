import { Text } from '@mantine/core'
import { RAINBOW_TEXT } from '../lookStyles'
import type { NickStyle } from '../types'

/** Имя бойца с префиксом, суффиксом и цветом из персонализации. */
export function Nick({ name, nick, size = 'sm', fw = 500, withTitle = false }: {
  name: string
  nick: NickStyle | null | undefined
  size?: string
  fw?: number
  withTitle?: boolean
}) {
  const rainbow = nick?.nick_color === 'rainbow'
  return (
    <>
      {nick?.prefix ? `${nick.prefix} ` : ''}
      <Text span size={size} fw={fw} c={rainbow ? undefined : (nick?.nick_color ?? undefined)}
        style={rainbow ? RAINBOW_TEXT : undefined}>
        {name}
      </Text>
      {nick?.suffix ? ` ${nick.suffix}` : ''}
      {withTitle && nick?.title && (
        <Text size="xs" c="dimmed" fs="italic">
          {nick.title}
        </Text>
      )}
    </>
  )
}
