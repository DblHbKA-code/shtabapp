import { Alert, Button, Center, Paper, PasswordInput, Stack, Text, Title } from '@mantine/core'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'

export function ChangePasswordPage() {
  const { user, reload, logout } = useAuth()
  const navigate = useNavigate()
  const [oldPassword, setOldPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const forced = user?.must_change_password

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (newPassword !== repeat) {
      setError('Пароли не совпадают')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      await api('/auth/change-password/', {
        method: 'POST',
        body: { old_password: oldPassword, new_password: newPassword },
      })
      await reload()
      navigate('/', { replace: true })
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось сменить пароль')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Center mih="100dvh" p="md">
      <Paper withBorder shadow="sm" p="xl" radius="md" w="100%" maw={400}>
        <form onSubmit={onSubmit}>
          <Stack>
            <div>
              <Title order={3}>Смена пароля</Title>
              {forced && (
                <Text c="dimmed" size="sm">
                  Вам выдан временный пароль. Придумайте свой, чтобы продолжить.
                </Text>
              )}
            </div>
            {error && <Alert color="red">{error}</Alert>}
            <PasswordInput
              label="Текущий пароль"
              value={oldPassword}
              onChange={(e) => setOldPassword(e.currentTarget.value)}
              autoComplete="current-password"
              required
            />
            <PasswordInput
              label="Новый пароль"
              description="Не короче 8 символов, не только цифры"
              value={newPassword}
              onChange={(e) => setNewPassword(e.currentTarget.value)}
              autoComplete="new-password"
              required
            />
            <PasswordInput
              label="Повторите новый пароль"
              value={repeat}
              onChange={(e) => setRepeat(e.currentTarget.value)}
              autoComplete="new-password"
              required
            />
            <Button type="submit" loading={submitting} fullWidth>
              Сохранить
            </Button>
            {forced ? (
              <Button variant="subtle" color="gray" onClick={logout}>
                Выйти
              </Button>
            ) : (
              <Button variant="subtle" color="gray" onClick={() => navigate(-1)}>
                Отмена
              </Button>
            )}
          </Stack>
        </form>
      </Paper>
    </Center>
  )
}
