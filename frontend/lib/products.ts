import { type ApiCategory, type ApiProduct } from '@/lib/api/catalog'
import { resolveMediaUrl } from '@/lib/api/client'

export type Category = 'Phones' | 'Cases' | 'Chargers' | 'Accessories' | (string & {})
export type ProductCondition = 'new' | 'refurbished' | 'used'

export type Product = {
  id: number
  slug: string
  name: string
  category: Category
  categorySlug: string
  type: 'phone' | 'accessory'
  condition: ProductCondition
  conditionLabel: string
  warrantyMonths: number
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

const CONDITION_LABELS: Record<ProductCondition, string> = {
  new: 'New',
  refurbished: 'Refurbished',
  used: 'Used',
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
  const isPhone = p.product_type === 'phone'

  const condition: ProductCondition = p.condition || 'new'
  const conditionLabel = p.condition_display || CONDITION_LABELS[condition]
  const warrantyMonths =
    typeof p.warranty_months === 'number' ? p.warranty_months : isPhone ? 24 : 12

  const rawPrimary = p.primary_image?.image || p.images?.[0]?.image
  const fallbackImage = isPhone ? '/images/p-phone-1.png' : '/images/p-case.png'
  const primaryUrl = resolveMediaUrl(rawPrimary, fallbackImage)

  const galleryUrls =
    p.images && p.images.length > 0
      ? p.images.map((img) => resolveMediaUrl(img.image, primaryUrl))
      : [primaryUrl]

  const stockQty = typeof p.stock_quantity === 'number' ? p.stock_quantity : 0
  const inStock = stockQty > 0

  const desc =
    p.description ||
    'Available in our Sofia store and online with Econt cash or card on delivery.'

  const shortText =
    p.short_description ||
    (p.description && p.description.length > 140
      ? `${p.description.slice(0, 137)}...`
      : desc)

  const warrantyText =
    warrantyMonths > 0 ? `${warrantyMonths} months` : 'No warranty'

  const baseDetails = [
    { label: 'Condition', value: conditionLabel },
    { label: 'Warranty', value: warrantyText },
    { label: 'Availability', value: inStock ? `${stockQty} in stock` : 'Out of stock' },
  ]

  const detailsList =
    p.details && p.details.length > 0
      ? [...p.details, ...baseDetails]
      : [
          { label: 'Category', value: catName },
          ...baseDetails,
          { label: 'Delivery', value: 'Econt (Cash/Card on delivery)' },
        ]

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
    condition,
    conditionLabel,
    warrantyMonths,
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