import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Info } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { toast } from "sonner";

import { PackSizePicker } from "../../components/domain";
import { Button, Field, PackPill } from "../../components/ui";
import { Modal } from "../../components/ui/overlay";
import { api, ApiError } from "../../lib/api";
import { REQUEST_LABEL } from "../../lib/format";
import { useLookups } from "../../lib/hooks";
import type { ChangeRequest, CountryAvailability, ProductWithAvailability, RequestType } from "../../lib/types";

export interface RequestDraft { product: ProductWithAvailability; state: CountryAvailability; type: RequestType }

const INTRO: Record<RequestType, string> = {
  activate: "Ask to sell this product in your country, in the pack sizes below.",
  deactivate: "Ask to stop selling this product in your country. Its pack sizes are kept in case it comes back.",
  change_pack_sizes: "Ask to change the pack sizes your country sells.",
};

export function RequestModal({ draft, onClose }: { draft: RequestDraft | null; onClose: () => void }) {
  const qc = useQueryClient();
  const allSizes = useLookups().data?.pack_sizes ?? [];
  const [sizes, setSizes] = useState<number[]>([]);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!draft) return;
    setNote("");
    setError(null);
    const current = draft.state.pack_sizes.map((p) => p.id);
    // start from what the country sells now, or every master size for a first activation
    setSizes(current.length ? current : draft.product.pack_sizes.map((p) => p.id));
  }, [draft]);

  const submit = useMutation({
    mutationFn: () => api.post<ChangeRequest>("/requests", {
      product_id: draft!.product.id, type: draft!.type,
      pack_size_ids: draft!.type === "deactivate" ? null : sizes,
      note: note.trim() || null,
    }),
    onSuccess: (r) => {
      ["requests", "availability"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      toast.success(`Request #${r.id} sent for review`, { description: "Your catalogue changes once the Super Admin approves it." });
      onClose();
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : "Could not send the request."),
  });

  if (!draft) return null;
  const { product, state, type } = draft;
  const current = state.pack_sizes.map((p) => p.id);
  const same = type === "change_pack_sizes" && sizes.length === current.length && sizes.every((s) => current.includes(s));
  const needsSizes = type !== "deactivate";

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (needsSizes && sizes.length === 0) return setError("Choose at least one pack size");
    if (same) return setError("These are already your pack sizes. Change at least one.");
    setError(null);
    submit.mutate();
  };

  return (
    <Modal open onClose={onClose} title={`${REQUEST_LABEL[type]}: ${product.name}`} description={INTRO[type]}
      footer={<>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant={type === "deactivate" ? "danger" : "primary"} type="submit" form="request-form" loading={submit.isPending}>
          Send for approval
        </Button>
      </>}>
      <form id="request-form" onSubmit={onSubmit} noValidate className="space-y-5">
        {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}

        {needsSizes ? (
          <Field label="Pack sizes for your country" hint={`This product is made in ${product.pack_sizes.map((p) => p.label).join(", ")}.`}>
            <PackSizePicker all={allSizes} allowed={product.pack_sizes.map((p) => p.id)} value={sizes}
              onChange={(v) => { setSizes(v); setError(null); }} error={!!error && sizes.length === 0} />
          </Field>
        ) : (
          <div>
            <p className="label">Currently sold in</p>
            <div className="flex flex-wrap gap-1.5">{state.pack_sizes.map((p) => <PackPill key={p.id} label={p.label} />)}</div>
          </div>
        )}

        <Field label="Note for the reviewer" htmlFor="note" optional>
          <textarea id="note" rows={3} maxLength={500} className="input resize-none" value={note}
            onChange={(e) => setNote(e.target.value)} placeholder="Why this change? e.g. Wholesalers are asking for 25 kg bags" />
        </Field>

        <p className="flex gap-2 rounded-lg bg-sky-50 px-3 py-2.5 text-xs leading-relaxed text-sky-800">
          <Info className="mt-px h-3.5 w-3.5 shrink-0" />
          Nothing changes on the public catalogue until the Super Admin approves this request.
        </p>
      </form>
    </Modal>
  );
}
