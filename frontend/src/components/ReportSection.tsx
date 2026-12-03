import {
  ActionIcon, Alert, Badge, Button, Group, Loader, Modal, NumberInput, Paper, Stack, Table, Text,
  Textarea, TextInput, Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import { formatDate, formatDateTime } from '../format'
import { REPORT_STATUS_COLORS, type ReportDetail } from '../types'
import { ExportFieldsModal } from './ExportFieldsModal'

/** Отчёт по проведённому мероприятию: заполнение, сдача, проверка, выгрузка. */
export function ReportSection({ eventId }: { eventId: number }) {
  const query = useQuery({
    queryKey: ['event', eventId, 'report'],
    queryFn: () => api<ReportDetail>(`/reports/${eventId}/`),
  })
  if (query.isPending) return <Loader size="sm" mt="xl" />
  if (query.error) return null
  // key: после сохранения форма берёт свежие данные
  return <ReportView key={`${query.data.status}-${query.dataUpdatedAt}`} report={query.data} />
}

function ReportView({ report }: { report: ReportDetail }) {
  const eventId = report.event.id
  const queryClient = useQueryClient()
  const perms = report.permissions
  const [description, setDescription] = useState(report.description)
  const [links, setLinks] = useState<string[]>(report.links.length ? report.links : [''])
  const [external, setExternal] = useState<number | string>(report.external_participants)
  const [returning, setReturning] = useState(false)
  const [comment, setComment] = useState('')
  const [error, setError] = useState<string | null>(null)

  const onDone = (data: ReportDetail) => {
    setError(null)
    setReturning(false)
    queryClient.setQueryData(['event', eventId, 'report'], data)
    queryClient.invalidateQueries({ queryKey: ['event', eventId] })
    queryClient.invalidateQueries({ queryKey: ['reports'] })
  }
  const onError = (err: unknown) => setError(err instanceof ApiError ? err.message : 'Ошибка')

  const body = () => ({
    description,
    links: links.map((l) => l.trim()).filter(Boolean),
    external_participants: external === '' ? 0 : Number(external),
  })
  const save = useMutation({
    mutationFn: async (submit: boolean) => {
      let data = await api<ReportDetail>(`/reports/${eventId}/`, { method: 'PATCH', body: body() })
      if (submit) data = await api<ReportDetail>(`/reports/${eventId}/submit/`, { method: 'POST' })
      return data
    },
    onSuccess: onDone,
    onError,
  })
  const review = useMutation({
    mutationFn: ({ name, payload }: { name: 'accept' | 'return'; payload?: unknown }) =>
      api<ReportDetail>(`/reports/${eventId}/${name}/`, { method: 'POST', body: payload }),
    onSuccess: onDone,
    onError,
  })
  const [exporting, setExporting] = useState(false)

  return (
    <>
      <Group justify="space-between" mt="xl" mb="xs">
        <Group gap="xs">
          <Title order={4}>Отчёт</Title>
          <Badge color={REPORT_STATUS_COLORS[report.status]} variant="light">
            {report.status_display}
          </Badge>
          {report.overdue && <Badge color="red">просрочен</Badge>}
        </Group>
        <Button size="xs" variant="light" onClick={() => setExporting(true)}>
          Скачать Excel
        </Button>
      </Group>

      {error && (
        <Alert color="red" mb="sm" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}
      {report.status === 'returned' && report.review_comment && (
        <Alert color="orange" title="Штаб вернул на доработку" mb="sm">
          {report.review_comment}
        </Alert>
      )}
      {perms.can_edit && report.status !== 'returned' && (
        <Text size="sm" c={report.overdue ? 'red' : 'dimmed'} mb="xs">
          Сдать до {formatDate(report.deadline)}
        </Text>
      )}

      <Paper withBorder p="md">
        <Text size="sm" mb="xs">
          <b>Участников из отрядов:</b> {report.participants_count} (по отметкам присутствия)
          {!perms.can_edit && (
            <>
              {' · '}
              <b>внешних:</b> {report.external_participants} · <b>всего:</b> {report.total_participants}
            </>
          )}
        </Text>

        {perms.can_edit ? (
          <Stack>
            <Textarea
              label="Описание"
              description="Как прошло мероприятие, итоги, результаты"
              autosize
              minRows={3}
              value={description}
              onChange={(e) => setDescription(e.currentTarget.value)}
            />
            <NumberInput
              label="Внешних участников"
              description="Не из отрядов: школьники, гости, благополучатели"
              min={0}
              maw={240}
              value={external}
              onChange={setExternal}
            />
            <Stack gap={6}>
              <Text size="sm" fw={500}>
                Ссылки на посты
              </Text>
              {links.map((link, i) => (
                <Group key={i} gap={6} wrap="nowrap">
                  <TextInput
                    placeholder="https://vk.com/..."
                    style={{ flex: 1 }}
                    value={link}
                    onChange={(e) => {
                      const value = e.currentTarget.value
                      setLinks((l) => l.map((x, j) => (j === i ? value : x)))
                    }}
                  />
                  {links.length > 1 && (
                    <ActionIcon
                      variant="subtle"
                      color="gray"
                      aria-label="Убрать ссылку"
                      onClick={() => setLinks((l) => l.filter((_, j) => j !== i))}
                    >
                      ✕
                    </ActionIcon>
                  )}
                </Group>
              ))}
              <Button variant="subtle" size="xs" w="fit-content" onClick={() => setLinks((l) => [...l, ''])}>
                + ещё ссылка
              </Button>
            </Stack>
            <Group justify="flex-end">
              <Button variant="default" loading={save.isPending} onClick={() => save.mutate(false)}>
                Сохранить
              </Button>
              {perms.can_submit && (
                <Button loading={save.isPending} onClick={() => save.mutate(true)}>
                  Сдать отчёт
                </Button>
              )}
            </Group>
          </Stack>
        ) : (
          <Stack gap="xs">
            {report.description ? (
              <Text style={{ whiteSpace: 'pre-wrap' }}>{report.description}</Text>
            ) : (
              <Text c="dimmed" size="sm">
                Отчёт ещё не заполнен.
              </Text>
            )}
            {report.links.map((l) => (
              <Text key={l} size="sm" component="a" href={l} target="_blank" rel="noreferrer" c="red.7">
                {l}
              </Text>
            ))}
            {report.submitted_at && (
              <Text size="xs" c="dimmed">
                Сдал: {report.submitted_by_name}, {formatDateTime(report.submitted_at)}
                {report.reviewed_by_name && report.status === 'accepted' ? ` · принял: ${report.reviewed_by_name}` : ''}
              </Text>
            )}
          </Stack>
        )}

        {(perms.can_accept || perms.can_return) && (
          <Group mt="md">
            {perms.can_accept && (
              <Button color="green" loading={review.isPending} onClick={() => review.mutate({ name: 'accept' })}>
                Принять отчёт
              </Button>
            )}
            {perms.can_return && (
              <Button variant="light" color="orange" onClick={() => setReturning(true)}>
                Вернуть на доработку
              </Button>
            )}
          </Group>
        )}
      </Paper>

      {report.participants.length > 0 && (
        <Table.ScrollContainer minWidth={0} mt="sm">
          <Table striped verticalSpacing={4}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>№</Table.Th>
                <Table.Th>ФИО</Table.Th>
                <Table.Th visibleFrom="sm">Отряд</Table.Th>
                <Table.Th visibleFrom="sm">Роль</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {report.participants.map((p, i) => (
                <Table.Tr key={p.id}>
                  <Table.Td>{i + 1}</Table.Td>
                  <Table.Td>
                    {p.full_name}
                    {/* на телефоне отряд и роль строкой под именем, чтобы таблица не уезжала за край */}
                    <Text size="xs" c="dimmed" hiddenFrom="sm">
                      {p.squad_name ?? '-'} · {p.role_display}
                    </Text>
                  </Table.Td>
                  <Table.Td visibleFrom="sm">{p.squad_name ?? '-'}</Table.Td>
                  <Table.Td visibleFrom="sm">{p.role_display}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}

      <ExportFieldsModal
        kind="event"
        path={`/reports/${eventId}/export/`}
        filename={`otchet-${eventId}.xlsx`}
        opened={exporting}
        onClose={() => setExporting(false)}
      />

      <Modal opened={returning} onClose={() => setReturning(false)} title="Вернуть отчёт на доработку">
        <Stack>
          <Textarea
            label="Что исправить"
            autosize
            minRows={3}
            value={comment}
            onChange={(e) => setComment(e.currentTarget.value)}
          />
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setReturning(false)}>
              Отмена
            </Button>
            <Button
              color="orange"
              disabled={comment.trim().length < 3}
              loading={review.isPending}
              onClick={() => review.mutate({ name: 'return', payload: { comment } })}
            >
              Вернуть
            </Button>
          </Group>
        </Stack>
      </Modal>
    </>
  )
}
