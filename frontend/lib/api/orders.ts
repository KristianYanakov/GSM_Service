import { apiRequest } from "./client";

export interface OrderCreatePayload {
  full_name: string;
  phone: string;
  email?: string;
  econt_office?: string;
  econt_office_code?: string;
  shipping_address?: string;
  notes?: string;
  website: string; // Honeypot field — stays empty for real users
  items: {
    product_id: number;
    quantity: number;
  }[];
}

export interface OrderItemRead {
  id: number;
  product_name: string;
  quantity: number;
  price_at_purchase: string;
}

export interface OrderRead {
  order_number: string;
  customer_name: string;
  phone_masked: string;
  delivery_summary: string;
  econt_tracking_number?: string;
  status: "pending" | "confirmed" | "shipped" | "delivered" | "paid" | "cancelled";
  total_price: string;
  created_at?: string;
  items: OrderItemRead[];
}

export const createOrder = (orderData: OrderCreatePayload): Promise<OrderRead> =>
  apiRequest<OrderRead>("/orders/", {
    method: "POST",
    body: JSON.stringify(orderData),
  });

export const getOrderByNumber = (orderNumber: string): Promise<OrderRead> =>
  apiRequest<OrderRead>(`/orders/${orderNumber}/`);

export interface EcontCity {
  name: string;
  name_bg: string;
}

export interface EcontOffice {
  code: string;
  name: string;
  name_en: string;
  city: string;
  city_en: string;
  address: string;
  address_bg: string;
  is_aps: boolean;
}

export interface EcontOfficesResponse {
  cities: EcontCity[];
  offices: EcontOffice[];
  total: number;
}

export const getEcontOffices = (params: {
  city?: string;
  search?: string;
} = {}): Promise<EcontOfficesResponse> => {
  const sp = new URLSearchParams();
  if (params.city) sp.set("city", params.city);
  if (params.search) sp.set("search", params.search);
  const qs = sp.toString();
  return apiRequest<EcontOfficesResponse>(
    `/orders/econt/offices/${qs ? `?${qs}` : ""}`,
    { cache: "no-store" }
  );
};