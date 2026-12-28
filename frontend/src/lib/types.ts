// Shapes returned by the API (see backend/app/schemas).

export type Role = "super_admin" | "country_admin";
export type ProductStatus = "active" | "inactive";
export type RequestType = "activate" | "deactivate" | "change_pack_sizes";
export type RequestStatus = "pending" | "approved" | "rejected";

export interface Country { id: number; code: string; name: string }
export interface PackSize { id: number; label: string; grams: number }
export interface Named { id: number; name: string }
export interface Category extends Named { subcategories: Named[] }
export interface UserRef { id: number; full_name: string; email: string }

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  country: Country | null;
}

export interface Lookups { countries: Country[]; pack_sizes: PackSize[]; categories: Category[] }

export interface Page<T> { items: T[]; total: number; page: number; page_size: number }

export interface Product {
  id: number;
  name: string;
  sku: string;
  description: string;
  category: Named;
  subcategory: Named | null;
  status: ProductStatus;
  pack_sizes: PackSize[];
  created_at: string;
  updated_at: string;
}

export interface ProductInput {
  name: string;
  sku: string;
  description: string;
  category_id: number;
  subcategory_id: number | null;
  pack_size_ids: number[];
  status: ProductStatus;
}

export interface CountryAvailability {
  country_id: number;
  code: string;
  name: string;
  is_available: boolean;
  pack_sizes: PackSize[];
  pending_request_id: number | null;
  pending_request_type: RequestType | null;
}

export interface ProductWithAvailability extends Product { countries: CountryAvailability[] }

export interface PublicProduct {
  id: number;
  name: string;
  sku: string;
  description: string;
  category: Named;
  subcategory: Named | null;
  pack_sizes: PackSize[];
}

export interface CountryState { is_available: boolean; pack_sizes: PackSize[] }
export interface Snapshot { is_available: boolean; pack_sizes: string[] }

export interface RequestEvent {
  id: number;
  action: "submitted" | "approved" | "rejected";
  remark: string | null;
  created_at: string;
  actor: UserRef;
}

export interface ChangeRequest {
  id: number;
  product: { id: number; name: string; sku: string; deleted: boolean };
  country: Country;
  type: RequestType;
  status: RequestStatus;
  pack_sizes: PackSize[];
  note: string | null;
  review_remark: string | null;
  requested_by: UserRef;
  reviewed_by: UserRef | null;
  created_at: string;
  reviewed_at: string | null;
  current: CountryState | null;
  applied_changes: { before: Snapshot; after: Snapshot } | null;
  events?: RequestEvent[];
}
