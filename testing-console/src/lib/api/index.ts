import { resolveUseMock } from '@/hooks/useApiHealth'
import { httpApi } from './httpApi'
import { mockApi } from './mockApi'

export const api = resolveUseMock() ? mockApi : httpApi
export type { TestingConsoleApi } from './types'
