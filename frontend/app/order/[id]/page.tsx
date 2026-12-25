import type { Metadata } from 'next'
import { OrderView } from '@/components/order/order-view'

export const metadata: Metadata = { title: 'Order confirmation', robots: { index: false } }

export default async function OrderPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = await params
  return <OrderView id={id.replace(/[^\w-]/g, '')} />
}