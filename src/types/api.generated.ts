// Auto-generated from FastAPI OpenAPI schema via scripts/generate_openapi_types.py

export interface AddressCreate {
  name: string;
  phone: string;
  line1?: string | null;
  address_line1?: string | null;
  line2?: string | null;
  address_line2?: string | null;
  hostel_block?: string | null;
  room_no?: string | null;
  city: string;
  state?: string;
  pincode?: string | null;
  postal_code?: string | null;
  is_default?: boolean;
}

export interface AddressPatch {
  name?: string | null;
  phone?: string | null;
  line1?: string | null;
  address_line1?: string | null;
  line2?: string | null;
  address_line2?: string | null;
  hostel_block?: string | null;
  room_no?: string | null;
  city?: string | null;
  state?: string | null;
  pincode?: string | null;
  postal_code?: string | null;
  is_default?: boolean | null;
}

export interface AddressRead {
  id: string;
  user_id: string;
  name: string;
  phone: string;
  address_line1: string;
  address_line2: string | null;
  hostel_block: string | null;
  room_no: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface AdminAlertItem {
  severity: "warning" | "critical" | "info";
  title: string;
  detail: string;
  href: string;
}

export interface AdminAuditLogRead {
  id: string;
  actor_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}

export interface AdminCouponCreate {
  code: string;
  type: "percent" | "flat";
  value: number;
  min_order_paise?: number;
  max_discount_paise?: number | null;
  usage_limit?: number | null;
  starts_at?: string | null;
  expires_at?: string | null;
  is_active?: boolean;
}

export interface AdminCouponPatch {
  type?: "percent" | "flat" | null;
  value?: number | null;
  min_order_paise?: number | null;
  max_discount_paise?: number | null;
  usage_limit?: number | null;
  starts_at?: string | null;
  expires_at?: string | null;
  is_active?: boolean | null;
}

export interface AdminCouponRead {
  id: string;
  code: string;
  type: string;
  value: number;
  min_order_paise: number;
  max_discount_paise: number | null;
  usage_limit: number | null;
  used_count: number;
  starts_at: string | null;
  expires_at: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AdminCustomerRead {
  id: string;
  name: string | null;
  phone: string | null;
  college: string | null;
  role: string;
  referral_code: string | null;
  order_count: number;
  total_spent_paise: number;
  created_at: string;
}

export interface AdminDropCreate {
  slug: string;
  title: string;
  subtitle?: string | null;
  badge?: string | null;
  description?: string | null;
  vibe_id?: string | null;
  bundle_price_paise?: number | null;
  banner_image?: string | null;
  starts_at: string;
  ends_at: string;
  is_active?: boolean;
  items?: Array<AdminDropItemInput>;
}

export interface AdminDropItemInput {
  product_id: string;
  drop_price_paise: number;
  drop_stock: number;
}

export interface AdminDropPatch {
  title?: string | null;
  subtitle?: string | null;
  badge?: string | null;
  description?: string | null;
  vibe_id?: string | null;
  bundle_price_paise?: number | null;
  starts_at?: string | null;
  ends_at?: string | null;
  is_active?: boolean | null;
  items?: Array<AdminDropItemInput> | null;
}

export interface AdminInventoryItem {
  id: string;
  sku: string;
  name: string;
  category: string;
  price_paise: number | null;
  cost_paise: number | null;
  stock: number;
  reserved: number;
  available: number;
  low_stock_threshold: number;
  is_active: boolean;
}

export interface AdminInventoryPage {
  items: Array<AdminInventoryItem>;
  total: number;
  limit: number;
  offset: number;
}

export interface AdminOrderPage {
  items: Array<AdminOrderSummary>;
  total: number;
  limit: number;
  offset: number;
}

export interface AdminOrderRefundInput {
  reason: string;
  restock?: boolean;
}

export interface AdminOrderShipInput {
  tracking_id: string;
  courier: string;
}

export interface AdminOrderStatusPatch {
  status: "pending" | "paid" | "packed" | "shipped" | "delivered" | "cancelled" | "refunded";
  note?: string | null;
}

export interface AdminOrderSummary {
  id: string;
  user_id: string | null;
  customer_name: string;
  customer_location: string;
  guest_email: string | null;
  guest_phone: string | null;
  item_count: number;
  subtotal_paise: number;
  discount_paise: number;
  shipping_paise: number;
  gst_paise: number;
  total_paise: number;
  status: string;
  payment_method: string;
  tracking_id: string | null;
  courier: string | null;
  created_at: string;
}

export interface AdminProductCreate {
  sku: string;
  name: string;
  description?: string | null;
  category: string;
  price_paise: number;
  mrp_paise: number;
  cost_paise: number;
  gst_rate?: number;
  stock?: number;
  low_stock_threshold?: number;
  images?: Array<string>;
  sprite_url?: string | null;
  space_anchors?: Record<string, unknown>;
  tags?: Array<string>;
  is_popular?: boolean;
  is_active?: boolean;
  vibes?: Array<ProductVibeWeightInput>;
}

export interface AdminProductPatch {
  name?: string | null;
  description?: string | null;
  category?: string | null;
  price_paise?: number | null;
  mrp_paise?: number | null;
  cost_paise?: number | null;
  gst_rate?: number | null;
  low_stock_threshold?: number | null;
  images?: Array<string> | null;
  sprite_url?: string | null;
  space_anchors?: Record<string, unknown> | null;
  tags?: Array<string> | null;
  is_popular?: boolean | null;
  is_active?: boolean | null;
  vibes?: Array<ProductVibeWeightInput> | null;
}

export interface AdminStatsRead {
  today_orders: number;
  today_revenue_paise: number;
  total_revenue_paise: number;
  aov_paise: number;
  pending_orders: number;
  cod_pending_orders: number;
  low_stock_count: number;
  out_of_stock_count: number;
  total_boxes: number;
  shared_boxes: number;
  share_rate_percent: number;
  avg_box_size: number;
  orders_by_status: Record<string, number>;
  daily_series: Array<DailyRevenuePoint>;
  top_products: Array<TopProductStat>;
  top_vibes: Array<VibeShareStat>;
  recent_orders: Array<AdminOrderSummary>;
  alerts: Array<AdminAlertItem>;
}

export interface Body_admin_import_products_csv_api_v1_admin_products_import_post {
  file: string;
}

export interface Body_admin_upload_product_image_api_v1_admin_products__product_id__image_post {
  file: string;
}

export interface BoxCollaboratorRead {
  id: string;
  box_id: string;
  user_id: string | null;
  display_name: string | null;
  role: string;
  created_at: string;
}

export interface BoxCreate {
  space: string;
  budget_tier: number;
  vibe: string;
  name?: string | null;
  auto_populate?: boolean;
}

export interface BoxCreated {
  id: string;
  owner_id?: string | null;
  name?: string | null;
  status?: string;
  space: string;
  budget_tier: number;
  vibe: string;
  total_paise: number;
  vibe_score: number;
  share_slug: string | null;
  items: Array<BoxItemRead>;
  created_at: string;
  updated_at: string;
  guest_token?: string | null;
}

export interface BoxInviteRead {
  box_id: string;
  invite_token: string;
  invite_path: string;
}

export interface BoxItemAddInput {
  qty?: number;
}

export interface BoxItemInput {
  product_id: string;
  qty: number;
}

export interface BoxItemRead {
  qty: number;
  added_by?: string | null;
  product: ProductRead;
}

export interface BoxItemsReplace {
  items: Array<BoxItemInput>;
}

export interface BoxJoinInput {
  invite_token: string;
  display_name?: string | null;
}

export interface BoxJoinResult {
  box: BoxRead;
  guest_token?: string | null;
  role: string;
}

export interface BoxPatch {
  space?: string | null;
  budget_tier?: number | null;
  vibe?: string | null;
  name?: string | null;
  status?: "draft" | "saved" | "ordered" | null;
}

export interface BoxRead {
  id: string;
  owner_id?: string | null;
  name?: string | null;
  status?: string;
  space: string;
  budget_tier: number;
  vibe: string;
  total_paise: number;
  vibe_score: number;
  share_slug: string | null;
  items: Array<BoxItemRead>;
  created_at: string;
  updated_at: string;
}

export interface BoxRecomputeRead {
  box_id: string;
  total_paise: number;
  budget_tier_paise: number;
  vibe_score: number;
  budget_status: "under_budget" | "on_budget" | "over_budget";
  over_budget_paise: number;
  warnings: Array<string>;
}

export interface BoxVoteInput {
  product_id: string;
  value: -1 | 1;
}

export interface CSVImportResult {
  created: number;
  updated: number;
  errors?: Array<string>;
}

export interface CheckoutItemInput {
  product_id: string;
  qty: number;
}

export interface CheckoutQuoteRead {
  subtotal_paise: number;
  discount_paise: number;
  shipping_paise: number;
  cod_fee_paise: number;
  gst_paise: number;
  total_paise: number;
  coupon_code?: string | null;
  free_shipping_applied: boolean;
  line_items: Array<QuotedLineItemRead>;
}

export interface CheckoutQuoteRequest {
  box_id?: string | null;
  items?: Array<CheckoutItemInput> | null;
  drop_slug?: string | null;
  coupon_code?: string | null;
  pincode?: string | null;
  payment_method?: "upi" | "card" | "cod";
}

export interface ClaimGuestDataInput {
  guest_token?: string | null;
  guest_tokens?: Array<string>;
}

export interface ClaimGuestDataResult {
  claimed_boxes: number;
  claimed_orders: number;
}

export interface DailyRevenuePoint {
  date: string;
  orders: number;
  revenue_paise: number;
}

export interface DropItemRead {
  id: string;
  product_id: string;
  drop_price_paise: number;
  drop_stock: number;
  product: ProductRead;
}

export interface DropRead {
  id: string;
  slug: string;
  title: string;
  subtitle?: string | null;
  badge?: string | null;
  description?: string | null;
  vibe_id?: string | null;
  bundle_price_paise?: number | null;
  banner_image?: string | null;
  starts_at: string;
  ends_at: string;
  is_active: boolean;
  status: "live" | "upcoming" | "ended";
  countdown_seconds: number;
  items: Array<DropItemRead>;
}

export interface HTTPValidationError {
  detail?: Array<ValidationError>;
}

export interface OrderAddressInput {
  name: string;
  phone: string;
  line1: string;
  line2?: string | null;
  hostel_block?: string | null;
  room_no?: string | null;
  college?: string | null;
  city: string;
  state?: string;
  pincode: string;
}

export interface OrderCreateRequest {
  box_id?: string | null;
  items?: Array<CheckoutItemInput> | null;
  drop_slug?: string | null;
  address: OrderAddressInput;
  guest_email?: string | null;
  guest_phone?: string | null;
  coupon_code?: string | null;
  payment_method?: "upi" | "card" | "cod";
}

export interface OrderEventRead {
  id: string;
  order_id: string;
  type: string;
  data: Record<string, unknown>;
  user_id: string | null;
  created_at: string;
}

export interface OrderItemRead {
  id: string;
  product_id: string | null;
  name_snapshot: string;
  unit_price_paise: number;
  qty: number;
}

export interface OrderRead {
  id: string;
  user_id?: string | null;
  guest_email?: string | null;
  guest_phone?: string | null;
  box_id?: string | null;
  address_snapshot: Record<string, unknown>;
  subtotal_paise: number;
  discount_paise: number;
  shipping_paise: number;
  gst_paise: number;
  total_paise: number;
  status: string;
  payment_method: string;
  tracking_id?: string | null;
  courier?: string | null;
  items: Array<OrderItemRead>;
  payment?: PaymentRead | null;
  razorpay_key_id?: string | null;
  guest_token?: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaymentRead {
  id: string;
  order_id: string;
  razorpay_order_id: string | null;
  razorpay_payment_id: string | null;
  amount_paise: number;
  status: string;
}

export interface PaymentVerifyRequest {
  order_id: string;
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

export interface ProductPage {
  items: Array<ProductRead>;
  total: number;
  limit: number;
  offset: number;
  page?: number;
}

export interface ProductRead {
  id: string;
  sku: string;
  name: string;
  description?: string | null;
  category: string;
  price_paise: number;
  mrp_paise: number;
  gst_rate?: number;
  stock: number;
  available_stock: number;
  images: Array<unknown>;
  sprite_url?: string | null;
  space_anchors?: Record<string, unknown>;
  tags?: Array<string>;
  is_popular?: boolean;
  is_active: boolean;
  vibes?: Array<ProductVibeRead>;
}

export interface ProductVibeRead {
  vibe: string;
  weight: number;
}

export interface ProductVibeWeightInput {
  vibe: string;
  weight: number;
}

export interface ProductVoteSummary {
  product_id: string;
  upvotes: number;
  downvotes: number;
  net_score: number;
  total_votes: number;
}

export interface ProfilePatch {
  name?: string | null;
  phone?: string | null;
  college?: string | null;
}

export interface ProfileRead {
  id: string;
  email?: string | null;
  name: string | null;
  phone: string | null;
  college: string | null;
  role: string;
  referral_code: string | null;
  referred_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface QuotedLineItemRead {
  product_id: string;
  name: string;
  qty: number;
  unit_price_paise: number;
  gst_rate: number;
  line_total_paise: number;
  gst_paise: number;
}

export interface RecommendRequest {
  vibe: string;
  budget_tier: number;
  space?: string;
  query?: string | null;
}

export interface RecommendResponse {
  vibe: string;
  budget_tier: number;
  space: string;
  total_paise: number;
  vibe_score: number;
  used_llm?: boolean;
  items: Array<ProductRead>;
}

export interface ReferralApplyInput {
  code: string;
}

export interface ReferralSummaryRead {
  referral_code: string;
  referred_by: string | null;
  total_referrals: number;
  pending_referrals: number;
  rewarded_referrals: number;
  total_reward_paise: number;
}

export interface ShippingCheckRead {
  pincode: string;
  serviceable: boolean;
  cod_available: boolean;
  estimated_days: number;
  zone: string;
  shipping_fee_paise: number;
  message: string;
}

export interface StockAdjustmentInput {
  qty_change: number;
  type: "restock" | "return" | "damage" | "loss" | "correction";
  reason: string;
  note?: string | null;
}

export interface StockAdjustmentResult {
  id: string;
  product_id: string;
  type: string;
  qty_change: number;
  stock_after: number;
  reason: string;
  note: string | null;
  created_at: string;
}

export interface TopProductStat {
  product_id: string | null;
  name: string;
  units_sold: number;
  revenue_paise: number;
}

export interface ValidationError {
  loc: Array<string | number>;
  msg: string;
  type: string;
  input?: unknown;
  ctx?: Record<string, unknown>;
}

export interface VibeRead {
  id: string;
  name: string;
  tagline?: string | null;
  description?: string | null;
  palette?: Record<string, unknown>;
  is_active?: boolean;
}

export interface VibeShareStat {
  vibe: string;
  boxes: number;
  share_percent: number;
}
