import { Alert, Button, Checkbox, Group, Modal, SimpleGrid, Stack, Text } from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { apiDownload, ApiError } from '../api'

/** Столбцы таблицы участников в Excel — в том же порядке, что на бэкенде. */
const FIELDS = [
  { value: 'num', label: '№' },
  { value: 'event_date', label: 'Дата мероприятия', summaryOnly: true },
  { value: 'event', label: 'Мероприятие', summaryOnly: true },
  { value: 'full_name', label: 'ФИО' },
  { value: 'study_group', label: 'Группа' },
  { value: 'squad', label: 'Отряд' },
  { value: 'role', label: 'Роль' },
  { value: 'faculty', label: 'Факультет' },
  { value: 'course', label: 'Курс' },
  { value: 'phone', label: 'Телефон' },
]

const DEFAULTS = {
  event: ['num', 'full_name', 'study_group'],
  summary: ['num', 'event_date', 'event', 'full_name', 'study_group'],
}

type Kind = keyof typeof DEFAULTS
const storageKey = (kind: Kind) => `shtab.export-fields.${kind}`

function loadFields(kind: Kind): string[] {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(kind)) ?? 'null')
    if (Array.isArray(saved) && saved.length) return saved
  } catch {
    // нет доступа к localStorage или испорченное значение — берём по умолчанию
  }
  return DEFAULTS[kind]
}

/**
 * Выгрузка в Excel с выбором столбцов таблицы участников.
 * path — адрес выгрузки с уже заданными фильтрами; fields добавляется сам.
 */
export function ExportFieldsModal({
  kind,
  path,
  filename,
  opened,
  onClose,
}: {
  kind: Kind
  path: string | null
  filename: string
  opened: boolean
  onClose: () => void
}) {
  const [fields, setFields] = useState<string[]>(() => loadFields(kind))
  const options = FIELDS.filter((f) => kind === 'summary' || !f.summaryOnly)

  const download = useMutation({
    mutationFn: () => {
      const ordered = options.map((f) => f.value).filter((v) => fields.includes(v))
      try {
        localStorage.setItem(storageKey(kind), JSON.stringify(ordered))
      } catch {
        // не запомнили выбор — не страшно
      }
      const sep = path!.includes('?') ? '&' : '?'
      return apiDownload(`${path}${sep}fields=${ordered.join(',')}`, filename)
    },
    onSuccess: onClose,
  })

  return (
    <Modal opened={opened} onClose={onClose} title="Выгрузка в Excel">
      <Stack>
        <Text size="sm" c="dimmed">
          Столбцы таблицы участников. Выбор запоминается.
          {kind === 'summary' && ' Листы «Мероприятия» и «По сферам» выгружаются целиком.'}
        </Text>
        <Checkbox.Group value={fields} onChange={setFields}>
          <SimpleGrid cols={2} spacing="xs">
            {options.map((f) => (
              <Checkbox key={f.value} value={f.value} label={f.label} />
            ))}
          </SimpleGrid>
        </Checkbox.Group>
        {download.error && (
          <Alert color="red">{download.error instanceof ApiError ? download.error.message : 'Не удалось выгрузить'}</Alert>
        )}
        <Group justify="space-between">
          <Button variant="subtle" color="gray" onClick={() => setFields(DEFAULTS[kind])}>
            По умолчанию
          </Button>
          <Group gap="xs">
            <Button variant="default" onClick={onClose}>
              Отмена
            </Button>
            <Button disabled={fields.length === 0 || !path} loading={download.isPending} onClick={() => download.mutate()}>
              Скачать
            </Button>
          </Group>
        </Group>
      </Stack>
    </Modal>
  )
}
