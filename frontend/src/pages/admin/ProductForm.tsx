import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useEffect, useState } from "react";
import { toast } from "sonner";

import { PackSizePicker } from "../../components/domain";
import { Button, Field } from "../../components/ui";
import { Drawer } from "../../components/ui/overlay";
import { api, ApiError } from "../../lib/api";
import { useLookups } from "../../lib/hooks";
import type { Product, ProductInput, ProductStatus } from "../../lib/types";

const SKU_RE = /^[A-Z0-9][A-Z0-9-]{1,38}[A-Z0-9]$/;
type Errors = Partial<Record<keyof ProductInput | "form", string>>;

const empty: ProductInput = { name: "", sku: "", description: "", category_id: 0, subcategory_id: null, pack_size_ids: [], status: "active" };

/** Same rules as the API (backend/app/schemas/product.py), so most mistakes are caught before sending. */
function validate(v: ProductInput): Errors {
  const e: Errors = {};
  if (v.name.trim().length < 2) e.name = "Enter a product name (at least 2 characters)";
  if (!SKU_RE.test(v.sku.trim().toUpperCase())) e.sku = "3–40 characters: letters, digits and hyphens (e.g. RICE-BAS-001)";
  if (!v.category_id) e.category_id = "Choose a category";
  if (v.pack_size_ids.length === 0) e.pack_size_ids = "Choose at least one pack size";
  if (v.description.length > 2000) e.description = "Keep the description under 2000 characters";
  return e;
}

export function ProductForm({ open, product, onClose }: { open: boolean; product: Product | null; onClose: () => void }) {
  const qc = useQueryClient();
  const lookups = useLookups().data;
  const [v, setV] = useState<ProductInput>(empty);
  const [errors, setErrors] = useState<Errors>({});

  useEffect(() => {
    if (!open) return;
    setErrors({});
    setV(product ? {
      name: product.name, sku: product.sku, description: product.description, category_id: product.category.id,
      subcategory_id: product.subcategory?.id ?? null, pack_size_ids: product.pack_sizes.map((p) => p.id), status: product.status,
    } : empty);
  }, [open, product]);

  const save = useMutation({
    mutationFn: (body: ProductInput) => product ? api.put<Product>(`/products/${product.id}`, body) : api.post<Product>("/products", body),
    onSuccess: (p) => {
      qc.invalidateQueries({ queryKey: ["products"] });
      qc.invalidateQueries({ queryKey: ["availability"] });
      qc.invalidateQueries({ queryKey: ["public"] });
      toast.success(product ? `Saved “${p.name}”` : `Created “${p.name}”`);
      onClose();
    },
    onError: (err) => {
      if (err instanceof ApiError) {
        const fields = err.fields as Errors;
        // a SKU clash comes back as 409; show it on the SKU field
        if (err.status === 409 && /SKU/i.test(err.message)) setErrors({ sku: err.message });
        else setErrors(Object.keys(fields).length ? fields : { form: err.message });
      } else setErrors({ form: "Could not save. Please try again." });
    },
  });

  const set = <K extends keyof ProductInput>(k: K, value: ProductInput[K]) => {
    setV((s) => ({ ...s, [k]: value }));
    if (errors[k]) setErrors((e) => ({ ...e, [k]: undefined }));
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const found = validate(v);
    setErrors(found);
    if (Object.keys(found).length) return;
    save.mutate({ ...v, name: v.name.trim(), sku: v.sku.trim().toUpperCase(), description: v.description.trim() });
  };

  const subs = lookups?.categories.find((c) => c.id === v.category_id)?.subcategories ?? [];
  const removedSizes = product ? product.pack_sizes.filter((p) => !v.pack_size_ids.includes(p.id)) : [];

  return (
    <Drawer open={open} onClose={onClose}
      title={product ? `Edit ${product.name}` : "New product"}
      subtitle={product ? <span className="sku">SKU {product.sku}</span> : "Added to the master catalogue. Countries request availability separately."}
      footer={
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Cancel</Button>
          <Button variant="primary" type="submit" form="product-form" loading={save.isPending}>
            {product ? "Save changes" : "Create product"}
          </Button>
        </div>
      }>
      <form id="product-form" onSubmit={submit} noValidate className="space-y-5">
        {errors.form && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{errors.form}</div>}

        <Field label="Product name" htmlFor="name" error={errors.name}>
          <input id="name" className={`input ${errors.name ? "input-error" : ""}`} value={v.name} maxLength={150}
            onChange={(e) => set("name", e.target.value)} placeholder="e.g. Basmati Rice" />
        </Field>

        <Field label="SKU" htmlFor="sku" error={errors.sku} hint="Unique. Saved in capitals.">
          <input id="sku" className={`input font-mono uppercase ${errors.sku ? "input-error" : ""}`} value={v.sku} maxLength={40}
            onChange={(e) => set("sku", e.target.value.toUpperCase().replace(/\s+/g, "-"))} placeholder="GRN-RICE-BAS-001" />
        </Field>

        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="Category" htmlFor="category" error={errors.category_id}>
            <select id="category" className={`input ${errors.category_id ? "input-error" : ""}`} value={v.category_id || ""}
              onChange={(e) => { set("category_id", Number(e.target.value)); set("subcategory_id", null); }}>
              <option value="" disabled>Choose…</option>
              {lookups?.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </Field>
          <Field label="Subcategory" htmlFor="subcategory" optional error={errors.subcategory_id}>
            <select id="subcategory" className="input" value={v.subcategory_id ?? ""} disabled={!subs.length}
              onChange={(e) => set("subcategory_id", e.target.value ? Number(e.target.value) : null)}>
              <option value="">{v.category_id ? (subs.length ? "None" : "No subcategories") : "Choose a category first"}</option>
              {subs.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </Field>
        </div>

        <Field label="Pack sizes" error={errors.pack_size_ids}
          hint="The sizes this product is made in. Each country sells some or all of them.">
          <PackSizePicker all={lookups?.pack_sizes ?? []} value={v.pack_size_ids}
            onChange={(ids) => set("pack_size_ids", ids)} error={!!errors.pack_size_ids} />
        </Field>
        {removedSizes.length > 0 && (
          <p className="-mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-800">
            Removing {removedSizes.map((s) => s.label).join(", ")} also removes {removedSizes.length === 1 ? "it" : "them"} from every country that sells this product.
          </p>
        )}

        <Field label="Description" htmlFor="description" optional error={errors.description}>
          <textarea id="description" rows={4} className="input resize-y" value={v.description} maxLength={2000}
            onChange={(e) => set("description", e.target.value)} placeholder="What it is, how it's used." />
        </Field>

        <Field label="Status" hint="Inactive products are hidden from the public catalogue in every country.">
          <div className="grid grid-cols-2 gap-2">
            {(["active", "inactive"] as ProductStatus[]).map((s) => (
              <label key={s} className={`flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2.5 text-sm transition ${v.status === s ? "border-brand-600 bg-brand-50 ring-2 ring-brand-600/15" : "border-ink-200 hover:bg-ink-50"}`}>
                <input type="radio" name="status" value={s} checked={v.status === s} onChange={() => set("status", s)} className="accent-brand-700" />
                <span className="font-medium capitalize">{s}</span>
              </label>
            ))}
          </div>
        </Field>
      </form>
    </Drawer>
  );
}
