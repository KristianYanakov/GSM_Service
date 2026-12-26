import { type ApiCategory, type ApiProduct } from '@/lib/api/catalog'
import { resolveMediaUrl } from '@/lib/api/client'

export type Category = 'Phones' | 'Cases' | 'Chargers' | 'Accessories' | (string & {})

export type Product = {
  id: number
  slug: string
  name: string
  category: Category
  categorySlug: string
  type: 'phone' | 'accessory'
  price: number
  inStock: boolean
  stockQuantity: number
  featured: boolean
  image: string
  gallery: string[]
  short: string
  description: string
  details: { label: string; value: string }[]
  addedAt: string
}

export type CategoryTile = {
  name: string
  slug: string
  image: string
  blurb: string
}

const CATEGORY_VISUAL_FALLBACKS: Record<string, { image: string; blurb: string }> = {
  phones: { image: '/images/cat-phones.png', blurb: 'New & refurbished' },
  phone: { image: '/images/cat-phones.png', blurb: 'New & refurbished' },
  cases: { image: '/images/cat-cases.png', blurb: 'Protection & style' },
  chargers: { image: '/images/cat-chargers.png', blurb: 'Fast & wireless' },
  accessories: { image: '/images/cat-accessories.png', blurb: 'Audio, power & more' },
}

export function adaptApiCategory(cat: ApiCategory): CategoryTile {
  const key = cat.slug.toLowerCase()
  const fallback = CATEGORY_VISUAL_FALLBACKS[key] || {
    image: '/images/cat-accessories.png',
    blurb: 'Explore our collection',
  }
  return {
    name: cat.name,
    slug: cat.slug,
    image: cat.image ? resolveMediaUrl(cat.image, fallback.image) : fallback.image,
    blurb: cat.blurb || fallback.blurb,
  }
}

export function adaptApiProduct(p: ApiProduct, index = 0): Product {
  const catName = p.category?.name || 'Accessories'
  const catSlug = p.category?.slug || catName.toLowerCase()
  const isPhone =
    p.product_type === 'phone' ||
    catSlug.includes('phone') ||
    catName.toLowerCase().includes('phone')

  const rawPrimary = p.primary_image?.image || p.images?.[0]?.image
  const fallbackImage = isPhone ? '/images/p-phone-1.png' : '/images/p-case.png'
  const primaryUrl = resolveMediaUrl(rawPrimary, fallbackImage)

  const galleryUrls =
    p.images && p.images.length > 0
      ? p.images.map((img) => resolveMediaUrl(img.image, primaryUrl))
      : [primaryUrl]

  const stockQty = typeof p.stock_quantity === 'number' ? p.stock_quantity : 10
  const inStock = stockQty > 0

  const desc =
    p.description ||
    'Available in our Sofia store and online with Econt cash or card on delivery.'

  // Uses short_description if you add it to Django later; otherwise derives a clean summary
  const shortText =
    p.short_description ||
    (p.description && p.description.length > 140
      ? `${p.description.slice(0, 137)}...`
      : desc)

  // Uses details array if you add it to Django later; otherwise provides structured specs
  const detailsList =
    p.details && p.details.length > 0
      ? p.details
      : [
          { label: 'Category', value: catName },
          { label: 'Availability', value: inStock ? `${stockQty} in stock` : 'Out of stock' },
          { label: 'Warranty', value: isPhone ? '24 months' : '12 months' },
          { label: 'Delivery', value: 'Econt (Cash/Card on delivery)' },
        ]

  // Uses is_featured / featured if you add it to Django later; otherwise marks top 4 as featured
  const isFeatured =
    typeof p.is_featured === 'boolean'
      ? p.is_featured
      : typeof p.featured === 'boolean'
        ? p.featured
        : index < 4

  return {
    id: p.id,
    slug: p.slug,
    name: p.name,
    category: catName,
    categorySlug: catSlug,
    type: isPhone ? 'phone' : 'accessory',
    price: typeof p.price === 'number' ? p.price : parseFloat(p.price) || 0,
    inStock,
    stockQuantity: stockQty,
    featured: isFeatured,
    image: primaryUrl,
    gallery: galleryUrls,
    short: shortText,
    description: desc,
    details: detailsList,
    addedAt: p.created_at || '2026-10-01',
  }
}

export function categorySlug(category: string) {
  return category.toLowerCase()
}