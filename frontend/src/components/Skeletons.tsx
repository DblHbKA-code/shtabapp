import { Skeleton, Stack } from '@mantine/core'

/** Скелетон списка карточек вместо спиннера на всю страницу. */
export function ListSkeleton({ rows = 4, height = 76 }: { rows?: number; height?: number }) {
  return (
    <Stack gap="xs" role="status" aria-label="Загрузка">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} height={height} radius="sm" />
      ))}
    </Stack>
  )
}

/** Скелетон страницы: заголовок и несколько блоков. */
export function PageSkeleton({ rows = 3, height = 96 }: { rows?: number; height?: number }) {
  return (
    <Stack gap="md" role="status" aria-label="Загрузка">
      <Skeleton height={28} width="55%" />
      <ListSkeleton rows={rows} height={height} />
    </Stack>
  )
}
