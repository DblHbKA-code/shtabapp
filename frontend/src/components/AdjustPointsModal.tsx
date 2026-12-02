import { Alert, Button, NumberInput, Stack, TextInput } from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import { MobileModal } from './MobileModal'

/** Начисление или списание баллов бойцу или отряду (руководство Штаба). */
export function AdjustPointsModal({
  target,
  opened,
  onClose,
  onDone,
}: {
  target: { user?: number; squad?: number; name: string }
  opened: boolean
  onClose: () => void
  onDone: () => void
}) {
  const [amount, setAmount] = useState<number | string>(10)
  const [comment, setComment] = useState('')
  const mutation = useMutation({
    mutationFn: () =>
      api('/game/adjustments/', {
        method: 'POST',
        body: { user: target.user ?? null, squad: target.squad ?? null, amount: Number(amount), comment },
      }),
    onSuccess: () => {
      setComment('')
      onDone()
      onClose()
    },
  })
  return (
    <MobileModal
      opened={opened}
      onClose={onClose}
      title={`Баллы: ${target.name}`}
      footer={
        <>
          <Button variant="default" onClick={onClose}>
            Отмена
          </Button>
          <Button
            disabled={!comment.trim() || !Number(amount)}
            loading={mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            {Number(amount) < 0 ? 'Списать' : 'Начислить'}
          </Button>
        </>
      }
    >
      <Stack>
        {mutation.error && (
          <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
        )}
        <NumberInput label="Сколько" description="Отрицательное число - списание" value={amount} onChange={setAmount} />
        <TextInput label="За что" required value={comment} onChange={(e) => setComment(e.currentTarget.value)} />
      </Stack>
    </MobileModal>
  )
}
