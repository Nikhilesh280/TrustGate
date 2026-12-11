import { useQuery, QueryClient } from '@tanstack/react-query'

export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 2000, refetchOnWindowFocus: true } },
})
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
  }
}
export async function api<T>(
  path: string,
  method = 'GET',
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch('/api/v1' + path, {
    method,
    signal,
    credentials: 'same-origin',
    headers: {
      'X-Requested-With': 'TrustGate',
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    const detail = data.error?.message || data.message || data.detail
    const message = Array.isArray(detail)
      ? detail.map((x) => x.loc?.slice(1).join(' ') + ' ' + x.msg).join('. ')
      : typeof detail === 'string'
        ? detail
        : 'The request could not be completed.'
    if (response.status === 401 && !path.startsWith('/auth/'))
      window.dispatchEvent(new Event('session-expired'))
    throw new ApiError(message, response.status)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
export function useData<T>(path: string, enabled = true) {
  return useQuery({
    queryKey: [path],
    queryFn: ({ signal }) => api<T>(path, 'GET', undefined, signal),
    enabled,
    refetchInterval: 6500,
    refetchIntervalInBackground: false,
  })
}
export function refresh() {
  void cache.invalidateQueries({ predicate: (query) => query.queryKey[0] !== 'session' })
}
export function clearSession() {
  void cache.cancelQueries()
  cache.setQueryData(['session'], null)
  cache.removeQueries({ predicate: (query) => query.queryKey[0] !== 'session' })
}
