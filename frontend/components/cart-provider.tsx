'use client'

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { getProductsByIds } from '@/lib/api/catalog'
import { adaptApiProduct, type Product } from '@/lib/products'
import { formatPrice } from '@/lib/site'

type CartLine = { product: Product; qty: number }
export type CartItem = { product: Product; qty: number; lineTotal: number }

export type Customer = {
  name: string
  phone: string
  email?: string
  econtOffice?: string
  address?: string
  notes?: string
}

export type PlacedOrder = {
  id: string
  items: CartItem[]
  total: number
  customer: Customer
  placedAt: string
}

type CartContextValue = {
  lastOrder: PlacedOrder | null
  setLastOrder: (order: PlacedOrder | null) => void
  items: CartItem[]
  count: number
  subtotal: number
  syncNotices: string[]
  clearSyncNotices: () => void
  syncCart: () => Promise<void>
  add: (product: Product, qty?: number) => boolean
  setQty: (slug: string, qty: number) => void
  remove: (slug: string) => void
  clear: () => void
}

const CartContext = createContext<CartContextValue | null>(null)

const MAX_QTY = 10
const STORAGE_KEY = 'gsm_shop_cart_v2'

export function getMaxAllowedQty(product: Product): number {
  if (typeof product.stockQuantity === 'number' && product.stockQuantity > 0) {
    return Math.min(MAX_QTY, product.stockQuantity)
  }
  return MAX_QTY
}

export function CartProvider({ children }: { children: React.ReactNode }) {
  const [lines, setLines] = useState<CartLine[]>([])
  const [lastOrder, setLastOrder] = useState<PlacedOrder | null>(null)
  const [syncNotices, setSyncNotices] = useState<string[]>([])
  const [hydrated, setHydrated] = useState(false)
  const linesRef = useRef<CartLine[]>([])
  linesRef.current = lines

  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (Array.isArray(parsed)) setLines(parsed)
      }
    } catch {
      // Ignore storage errors
    } finally {
      setHydrated(true)
    }
  }, [])

  useEffect(() => {
    if (!hydrated) return
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(lines))
    } catch {
      // Ignore storage errors
    }
  }, [lines, hydrated])

  const clearSyncNotices = useCallback(() => setSyncNotices([]), [])

  const syncCart = useCallback(async () => {
    const currentLines = linesRef.current
    if (currentLines.length === 0) return

    const ids = Array.from(new Set(currentLines.map((l) => l.product.id).filter(Boolean)))
    if (ids.length === 0) return

    try {
      const apiProducts = await getProductsByIds(ids)
      const freshById = new Map(apiProducts.map((p) => [p.id, adaptApiProduct(p)]))
      const notices: string[] = []
      const updatedLines: CartLine[] = []

      for (const line of currentLines) {
        const fresh = freshById.get(line.product.id)
        if (!fresh || !fresh.inStock || fresh.stockQuantity <= 0) {
          notices.push(`${line.product.name} is no longer available and was removed from your cart.`)
          continue
        }

        const maxAllowed = getMaxAllowedQty(fresh)
        let nextQty = line.qty
        if (nextQty > maxAllowed) {
          nextQty = maxAllowed
          notices.push(
            `${fresh.name} quantity was adjusted to ${maxAllowed} based on current stock.`
          )
        }

        if (fresh.price !== line.product.price) {
          notices.push(
            `${fresh.name} price updated from ${formatPrice(line.product.price)} to ${formatPrice(fresh.price)}.`
          )
        }

        updatedLines.push({ product: fresh, qty: nextQty })
      }

      setLines(updatedLines)
      setSyncNotices(notices)
    } catch {
      // Keep current cart if API is temporarily unreachable
    }
  }, [])

  const value = useMemo<CartContextValue>(() => {
    const items: CartItem[] = lines.map((line) => ({
      product: line.product,
      qty: line.qty,
      lineTotal: line.product.price * line.qty,
    }))
    const subtotal = items.reduce((sum, i) => sum + i.lineTotal, 0)

    return {
      lastOrder,
      setLastOrder,
      items,
      count: items.reduce((sum, i) => sum + i.qty, 0),
      subtotal,
      syncNotices,
      clearSyncNotices,
      syncCart,
      add: (product, qty = 1) => {
        if (!product || !product.inStock || product.stockQuantity <= 0) return false

        const maxAllowed = getMaxAllowedQty(product)
        const existing = lines.find((l) => l.product.slug === product.slug)

        if (existing && existing.qty >= maxAllowed) {
          return false
        }

        setLines((prev) => {
          const curr = prev.find((l) => l.product.slug === product.slug)
          if (curr) {
            return prev.map((l) =>
              l.product.slug === product.slug
                ? { ...l, product, qty: Math.min(maxAllowed, l.qty + qty) }
                : l,
            )
          }
          return [...prev, { product, qty: Math.min(maxAllowed, qty) }]
        })
        return true
      },
      setQty: (slug, qty) =>
        setLines((prev) =>
          prev.map((l) => {
            if (l.product.slug !== slug) return l
            const maxAllowed = getMaxAllowedQty(l.product)
            return { ...l, qty: Math.max(1, Math.min(maxAllowed, qty)) }
          }),
        ),
      remove: (slug) => setLines((prev) => prev.filter((l) => l.product.slug !== slug)),
      clear: () => {
        setLines([])
        setSyncNotices([])
      },
    }
  }, [lines, lastOrder, syncNotices, clearSyncNotices, syncCart])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart must be used inside CartProvider')
  return ctx
}

export { MAX_QTY }