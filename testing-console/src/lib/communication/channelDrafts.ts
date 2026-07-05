import { getDraftForTemplate, templateLabel } from '@/data/mockCommunication'
import { mockCases } from '@/data/mockCases'
import type { CommunicationChannel, CustomerDraft } from '@/types'

export function caseContactDefaults(caseId: string): { email: string; customerName: string } {
  const caseData = mockCases.find((c) => c.case_id === caseId)
  return {
    email: caseData?.customer_email ?? '',
    customerName: caseData?.customer_name ?? 'Customer',
  }
}

function shortenForSms(text: string, max = 320): string {
  const oneLine = text.replace(/\s+/g, ' ').trim()
  if (oneLine.length <= max) return oneLine
  return `${oneLine.slice(0, max - 3)}...`
}

export function adaptDraftForChannel(
  base: CustomerDraft,
  channel: CommunicationChannel,
  caseId: string,
  templateId?: string,
): CustomerDraft {
  const caseData = mockCases.find((c) => c.case_id === caseId)
  const customerName = caseData?.customer_name ?? 'Customer'
  const template = templateId ? templateLabel(templateId) : 'Account notice'

  if (channel === 'email') {
    return { ...base, to: '— enter recipient email below —', approval_status: base.approval_status }
  }

  if (channel === 'sms') {
    const smsBody = shortenForSms(
      `RetailRisk: Hi ${customerName}, regarding ${caseId}. ${base.body.split('\n').find((l) => l.trim() && !l.startsWith('Dear'))?.trim() ?? base.subject} Reply STOP to opt out.`,
    )
    return {
      ...base,
      from: 'RetailRisk Alerts',
      to: '— enter mobile number below —',
      subject: '',
      body: smsBody,
      footer: 'SMS — standard rates may apply.',
    }
  }

  if (channel === 'in_app') {
    return {
      ...base,
      from: 'Retail Risk — Secure Inbox',
      to: '— enter in-app user ID below —',
      subject: `Action needed: ${template}`,
      body: [
        `Hi ${customerName},`,
        '',
        'We posted an update about recent account activity. Open the app to review details and respond if needed.',
        '',
        base.body.split('\n').slice(0, 4).join('\n'),
        '',
        'Tap “View case” in the mobile app to continue.',
      ].join('\n'),
      footer: 'In-app message — not sent externally.',
    }
  }

  // callback_script
  return {
    ...base,
    from: 'Outbound Callback Queue',
    to: '— enter callback number below —',
    subject: `Callback script — ${caseId}`,
    body: [
      'AGENT OPENING:',
      `"Hello, may I speak with ${customerName}? This is [Agent Name] from Retail Risk regarding a recent account review."`,
      '',
      'KEY POINTS:',
      `- Case reference: ${caseId}`,
      `- Reason: ${base.subject}`,
      `- Customer email on file: ${caseData?.customer_email ?? 'unknown'}`,
      '',
      'TALK TRACK:',
      base.body,
      '',
      'CLOSE:',
      '"Is there anything else I can clarify? We will follow up in writing if needed. Thank you for your time."',
    ].join('\n'),
    footer: 'Callback script for live agent — queue outbound dial after approval.',
  }
}

export function buildAllChannelDrafts(
  base: CustomerDraft,
  caseId: string,
  templateId?: string,
): Record<CommunicationChannel, CustomerDraft> {
  const channels: CommunicationChannel[] = ['email', 'sms', 'in_app', 'callback_script']
  return Object.fromEntries(
    channels.map((channel) => [channel, adaptDraftForChannel(base, channel, caseId, templateId)]),
  ) as Record<CommunicationChannel, CustomerDraft>
}

export function previewDraftForChannel(
  channel: CommunicationChannel,
  caseId: string,
  templateId: string,
): CustomerDraft {
  const base = getDraftForTemplate(templateId, undefined, caseId)
  return adaptDraftForChannel(base, channel, caseId, templateId)
}
