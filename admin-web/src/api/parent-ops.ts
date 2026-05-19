import request from '@/utils/http'
import type { PagedResponse } from '../../../shared-contracts/src/contracts'

type SearchParams = Api.ParentOps.DomainSearchParams
type Overview = Api.ParentOps.DomainOverview
type Detail = Api.ParentOps.DomainDetail
type ActionPayload = Api.ParentOps.DomainActionPayload
type ListResponse<T = Api.ParentOps.DomainListItem> = Api.ParentOps.DomainListResponse<T>

const buildDomainUrl = (domain: string, suffix = '') => {
  const safeDomain = domain.replace(/^\/+|\/+$/g, '')
  const safeSuffix = suffix.replace(/^\/+/, '')
  return `/admin/${safeDomain}${safeSuffix ? `/${safeSuffix}` : ''}`
}

function toDomainListResponse<T = Api.ParentOps.DomainListItem>(
  response: PagedResponse<T>
): ListResponse<T> {
  return {
    records: response.items,
    current: response.page,
    size: response.pageSize,
    total: response.total
  }
}

export async function fetchParentOpsList<T = Api.ParentOps.DomainListItem>(
  domain: string,
  params: SearchParams
) {
  const response = await request.get<PagedResponse<T>>({
    url: buildDomainUrl(domain),
    params
  })
  return toDomainListResponse(response)
}

export function fetchParentOpsOverview(domain: string, params?: SearchParams) {
  return request.get<Overview>({
    url: buildDomainUrl(domain, 'overview'),
    params
  })
}

export function fetchParentOpsDetail(domain: string, id: string | number) {
  return request.get<Detail>({
    url: buildDomainUrl(domain, `${id}`)
  })
}

export function submitParentOpsAction(domain: string, action: string, data?: ActionPayload) {
  return request.post<Detail>({
    url: buildDomainUrl(domain, action),
    data,
    showSuccessMessage: true
  })
}
