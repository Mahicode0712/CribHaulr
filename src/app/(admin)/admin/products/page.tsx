"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { ProductRead } from "@/types/api.generated";

export default function AdminProductsPage() {
  const [products, setProducts] = useState<ProductRead[]>([]);
  const [search, setSearch] = useState("");
  const [showNew, setShowNew] = useState(false);
  const [form, setForm] = useState({
    sku: "",
    name: "",
    category: "Decor",
    priceInr: 299,
    stock: 20,
    vibe: "cozy",
    weight: 0.9,
  });
  const [csvMsg, setCsvMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    const res = await api.admin.listProducts(search || undefined);
    setProducts(res.items);
  }, [search]);

  useEffect(() => {
    let active = true;
    api.admin.listProducts(search || undefined).then((res) => {
      if (active) setProducts(res.items);
    });
    return () => { active = false; };
  }, [search]);

  const createProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.admin.createProduct({
      sku: form.sku,
      name: form.name,
      category: form.category,
      price_paise: form.priceInr * 100,
      mrp_paise: Math.round(form.priceInr * 120),
      cost_paise: Math.round(form.priceInr * 50),
      stock: form.stock,
      vibes: [{ vibe: form.vibe, weight: form.weight }],
    });
    setShowNew(false);
    setForm({ sku: "", name: "", category: "Decor", priceInr: 299, stock: 20, vibe: "cozy", weight: 0.9 });
    await load();
  };

  const toggleActive = async (p: ProductRead) => {
    await api.admin.updateProduct(p.id, { is_active: !p.is_active });
    await load();
  };

  const softDelete = async (id: string) => {
    await api.admin.deleteProduct(id);
    await load();
  };

  const handleCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const res = await api.admin.importProductsCsv(file);
    setCsvMsg(`Imported: ${res.created} created, ${res.updated} updated`);
    await load();
  };

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search products..."
          className="h-9 w-64 rounded-[7px] border border-[#E2D8C8] bg-white px-3 text-[11px]"
        />
        <div className="flex items-center gap-2">
          <label className="flex h-9 cursor-pointer items-center rounded-[7px] border border-[#E2D8C8] bg-white px-3 text-[11px] font-medium">
            Import CSV
            <input type="file" accept=".csv" onChange={handleCsv} className="hidden" />
          </label>
          <button onClick={() => setShowNew(true)} className="h-9 rounded-[7px] bg-[#3B2A20] px-3.5 text-[11px] font-semibold text-[#FAF7F0]">
            + New product
          </button>
        </div>
      </div>

      {csvMsg && <p className="mb-3 text-[11px] text-[#35715B]">{csvMsg}</p>}

      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[740px] border-collapse text-left">
            <thead>
              <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
                <th className="px-4 font-medium">SKU</th>
                <th className="px-3 font-medium">Name</th>
                <th className="px-3 font-medium">Category</th>
                <th className="px-3 font-medium">Price</th>
                <th className="px-3 font-medium">Status</th>
                <th className="px-4 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id} className="h-12 border-b border-[#F1ECE4] text-[10px] last:border-0">
                  <td className="px-4 font-mono text-[9px]">{p.sku}</td>
                  <td className="px-3 font-medium">{p.name}</td>
                  <td className="px-3">{p.category}</td>
                  <td className="px-3 tabular-nums">{formatINR(Math.round(p.price_paise / 100))}</td>
                  <td className="px-3">
                    <span className={`rounded-full px-2 py-0.5 text-[9px] ${p.is_active ? "bg-[#EDF5EF] text-[#35715B]" : "bg-[#EFEFEA] text-[#6D684F]"}`}>
                      {p.is_active ? "Active" : "Hidden"}
                    </span>
                  </td>
                  <td className="px-4 text-right">
                    <button onClick={() => toggleActive(p)} className="mr-2 text-[9px] font-semibold text-[#694F40] hover:underline">
                      {p.is_active ? "Hide" : "Activate"}
                    </button>
                    <button onClick={() => softDelete(p.id)} className="text-[9px] font-semibold text-[#A44A3E] hover:underline">
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {showNew && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <form onSubmit={createProduct} className="w-full max-w-md rounded-[10px] border border-[#E2D8C8] bg-white p-5 shadow-lg">
            <h2 className="text-[14px] font-semibold">Create Product</h2>
            <div className="mt-4 grid grid-cols-2 gap-3 text-[11px]">
              <label className="block"><span className="text-[#7D6B59]">SKU</span><input required value={form.sku} onChange={(e) => setForm({ ...form, sku: e.target.value })} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Category</span>
                <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-2">
                  <option>Decor</option><option>Desk</option><option>Comfort</option><option>Utility</option><option>Fun</option>
                </select>
              </label>
              <label className="col-span-2 block"><span className="text-[#7D6B59]">Name</span><input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Price (INR)</span><input type="number" required value={form.priceInr} onChange={(e) => setForm({ ...form, priceInr: Number(e.target.value) })} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Initial Stock</span><input type="number" required value={form.stock} onChange={(e) => setForm({ ...form, stock: Number(e.target.value) })} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setShowNew(false)} className="h-8 rounded-[6px] border border-[#E2D8C8] px-3 text-[11px]">Cancel</button>
              <button type="submit" className="h-8 rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]">Create</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
