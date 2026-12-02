import { Flex, Modal, type ModalProps } from '@mantine/core'
import { useMediaQuery } from '@mantine/hooks'
import type { FormEventHandler, ReactNode } from 'react'

/** Телефон: до брейкпоинта sm (48em), как везде в приложении. */
export const useIsMobile = () => useMediaQuery('(max-width: 48em)', false, { getInitialValueInEffect: false }) ?? false

/**
 * Модальное окно: на телефоне открывается на весь экран, кнопки действий закреплены внизу
 * (главная - последней в footer, на телефоне она выше и на всю ширину). С onSubmit содержимое
 * и кнопки лежат в одной форме, поэтому кнопка type="submit" в footer работает.
 */
export function MobileModal({
  footer,
  onSubmit,
  children,
  ...props
}: Omit<ModalProps, 'fullScreen' | 'children'> & {
  footer: ReactNode
  onSubmit?: FormEventHandler<HTMLFormElement>
  children: ReactNode
}) {
  const mobile = useIsMobile()
  const Root = onSubmit ? 'form' : 'div'
  const footerBox = (
    <Flex
      direction={mobile ? 'column-reverse' : 'row'}
      justify="flex-end"
      gap="xs"
      mt={mobile ? 0 : 'md'}
      style={
        mobile
          ? {
              padding: '12px 16px calc(12px + env(safe-area-inset-bottom))',
              borderTop: '1px solid var(--mantine-color-default-border)',
              background: 'var(--mantine-color-body)',
            }
          : undefined
      }
    >
      {footer}
    </Flex>
  )
  return (
    <Modal
      fullScreen={mobile}
      transitionProps={mobile ? { transition: 'slide-up' } : undefined}
      styles={
        mobile
          ? {
              content: { display: 'flex', flexDirection: 'column', overflow: 'hidden' },
              header: { paddingTop: 'calc(var(--mantine-spacing-md) + env(safe-area-inset-top))' },
              body: { flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', padding: 0 },
            }
          : undefined
      }
      {...props}
    >
      <Root
        onSubmit={onSubmit}
        style={mobile ? { display: 'flex', flexDirection: 'column', flex: 1, minHeight: 0 } : undefined}
      >
        <div style={mobile ? { flex: 1, minHeight: 0, overflowY: 'auto', padding: 16 } : undefined}>{children}</div>
        {footerBox}
      </Root>
    </Modal>
  )
}
