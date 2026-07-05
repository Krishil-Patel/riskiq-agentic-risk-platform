import { getDraftForTemplate } from '@/data/mockCommunication'
import type { CustomerDraft } from '@/types'

export function mapApiCommDraft(api: Record<string, unknown>, caseId?: string): CustomerDraft {
  const templateId = String(api.template_id ?? 'payment_delay_notice')
  const resolvedCaseId = caseId ?? (typeof api.case_id === 'string' ? api.case_id : undefined)
  const base = getDraftForTemplate(templateId, undefined, resolvedCaseId)
  const reviewStatus = String(api.review_status ?? 'pending_business_review')

  return {
    ...base,
    subject: String(api.subject ?? base.subject),
    body: String(api.draft_body ?? base.body),
    approval_status:
      reviewStatus === 'approved' || reviewStatus === 'business_approved'
        ? 'approved'
        : reviewStatus === 'rejected'
          ? 'rejected'
          : 'pending',
  }
}

export function mapAgentCommOutput(
  output: Record<string, unknown>,
  approved: boolean,
  caseId?: string,
): CustomerDraft | null {
  const templateId = output.template_id as string | undefined
  if (!templateId) return null

  const resolvedCaseId = caseId ?? (typeof output.case_id === 'string' ? output.case_id : undefined)
  const base = getDraftForTemplate(templateId, undefined, resolvedCaseId)
  return {
    ...base,
    subject: String(output.subject ?? base.subject),
    body: String(output.draft_body ?? base.body),
    approval_status: approved ? 'approved' : 'pending',
  }
}
