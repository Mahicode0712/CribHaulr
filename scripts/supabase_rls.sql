-- CribHaulr Supabase Row Level Security (RLS) Policy Reference
-- Note: The FastAPI backend connects using the Postgres service connection / secret role,
-- enforcing ownership, guest_token, and admin RBAC in application dependencies.
-- Enable these RLS policies in Supabase SQL Editor if direct PostgREST / Supabase client
-- table reads/writes are ever used alongside FastAPI.

ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE addresses ENABLE ROW LEVEL SECURITY;
ALTER TABLE boxes ENABLE ROW LEVEL SECURITY;
ALTER TABLE box_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;

-- Profiles: users can view and update only their own profile
CREATE POLICY "profiles_select_own"
  ON profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "profiles_update_own"
  ON profiles FOR UPDATE
  USING (auth.uid() = id)
  WITH CHECK (auth.uid() = id);

-- Addresses: users can read/write only their own addresses
CREATE POLICY "addresses_crud_own"
  ON addresses FOR ALL
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

-- Boxes: users can read/write only boxes they own (or shared boxes with a share_slug)
CREATE POLICY "boxes_select_own_or_shared"
  ON boxes FOR SELECT
  USING (auth.uid() = owner_id OR share_slug IS NOT NULL);

CREATE POLICY "boxes_modify_own"
  ON boxes FOR ALL
  USING (auth.uid() = owner_id)
  WITH CHECK (auth.uid() = owner_id);

-- Box items follow box ownership
CREATE POLICY "box_items_own"
  ON box_items FOR ALL
  USING (
    EXISTS (
      SELECT 1 FROM boxes b
      WHERE b.id = box_items.box_id AND b.owner_id = auth.uid()
    )
  );

-- Orders: users can read only their own orders
CREATE POLICY "orders_select_own"
  ON orders FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "order_items_select_own"
  ON order_items FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM orders o
      WHERE o.id = order_items.order_id AND o.user_id = auth.uid()
    )
  );
