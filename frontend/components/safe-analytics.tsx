'use client'

import { Analytics, type BeforeSendEvent } from '@vercel/analytics/next'

function redactOrderUrls (event: BeforeSendEvent): BeforeSendEvent | null {
    if (event.url.includes('/order/')) {
        return {
            ...event,
            url: event.url.replace(/\/order\/[^/?#]+/, '/order/[redacted]'),
        }
    }
    return event
}

export function SafeAnalytics () {
    return <Analytics beforeSend={redactOrderUrls} />
}