export const toneClassMap = {
  primary: 'bg-theme/12 text-theme',
  success: 'bg-success/12 text-success',
  warning: 'bg-warning/12 text-warning',
  danger: 'bg-error/12 text-error',
  info: 'bg-g-200 text-g-700'
} as const

export const formatMetricValue = (
  value: string | number | boolean | null | undefined,
  suffix = ''
): string => {
  if (value == null || value === '') {
    return '--'
  }

  if (typeof value === 'boolean') {
    return value ? `是${suffix}` : `否${suffix}`
  }

  return `${value}${suffix}`
}

export const normalizeActionPayload = (
  row: Api.ParentOps.DomainListItem,
  payload?: (row: Api.ParentOps.DomainListItem) => Api.ParentOps.DomainActionPayload
) => {
  if (payload) {
    return payload(row)
  }

  return {
    id: row.id
  }
}

export const buildDateRangeParams = (range?: string[]) => {
  const [startDate, endDate] = Array.isArray(range) ? range : [undefined, undefined]
  return {
    startDate,
    endDate
  }
}
