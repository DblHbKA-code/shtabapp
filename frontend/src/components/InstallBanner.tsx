import { Alert, Button, Group, Text } from '@mantine/core'
import { useEffect, useState } from 'react'

interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

const DISMISS_KEY = 'shtab.install-dismissed'

function dismissed() {
  try {
    return localStorage.getItem(DISMISS_KEY) === '1'
  } catch {
    return false
  }
}

/** Предложение установить приложение на телефон (Android/ПК - кнопка, iPhone - подсказка). */
export function InstallBanner() {
  const [prompt, setPrompt] = useState<InstallPromptEvent | null>(null)
  const [hidden, setHidden] = useState(dismissed)
  const standalone = window.matchMedia('(display-mode: standalone)').matches
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent)

  useEffect(() => {
    const onPrompt = (e: Event) => {
      e.preventDefault()
      setPrompt(e as InstallPromptEvent)
    }
    window.addEventListener('beforeinstallprompt', onPrompt)
    return () => window.removeEventListener('beforeinstallprompt', onPrompt)
  }, [])

  if (standalone || hidden || (!prompt && !ios)) return null

  const close = () => {
    try {
      localStorage.setItem(DISMISS_KEY, '1')
    } catch {
      // без localStorage просто скроем до перезагрузки
    }
    setHidden(true)
  }

  return (
    <Alert color="red" variant="light" mb="lg" withCloseButton onClose={close} title="Установите приложение">
      {prompt ? (
        <Group justify="space-between">
          <Text size="sm">Штаб СО будет открываться с экрана телефона и присылать уведомления.</Text>
          <Button size="xs" onClick={async () => {
            await prompt.prompt()
            await prompt.userChoice
            setPrompt(null)
          }}>
            Установить
          </Button>
        </Group>
      ) : (
        <Text size="sm">
          В Safari нажмите «Поделиться», затем «На экран „Домой“». После этого можно включить уведомления.
        </Text>
      )}
    </Alert>
  )
}
