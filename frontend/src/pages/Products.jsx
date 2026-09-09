import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import {
  GoldButton, ProductCard, QuietButton, SectionHeading, StatTile,
} from "@/components/alexander/WorkCards";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatAlexCompact } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const TABS = [
  { id: "browse", label: "Marketplace" },
  { id: "mine", label: "My Creations" },
  { id: "create", label: "Create" },
];

export default function Products() {
  const [params, setParams] = useSearchParams();
  const tab = TABS.some((t) => t.id === params.get("tab")) ? params.get("tab") : "browse";

  const [browse, setBrowse] = useState(null);
  const [mine, setMine] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    title: "", description: "", product_type: "SOFTWARE", price: "", version: "1.0",
    reference_url: "", skills: "",
  });

  const setTab = (next) => {
    const updated = new URLSearchParams(params);
    updated.set("tab", next);
    setParams(updated, { replace: true });
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      if (tab === "mine" || tab === "create") {
        const { data } = await api.get("/products/mine");
        setMine(data);
      } else {
        const { data } = await api.get("/products");
        setBrowse(data);
      }
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => { load(); }, [load]);

  const act = async (request, message) => {
    setBusy(true);
    try {
      await request();
      toast.success(message);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const open = (product) => {
    if (product.is_creator) {
      setTab("mine");
      return;
    }
    if (product.owned) {
      toast.success("You already own this creation.");
      return;
    }
    act(() => api.post(`/products/${product.product_id}/purchase`),
        "Acquired. ALEX transferred to the creator.");
  };

  const create = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      await api.post("/products", {
        title: form.title,
        description: form.description || undefined,
        product_type: form.product_type,
        price: form.price || "0",
        version: form.version || "1.0",
        reference_url: form.reference_url || undefined,
        skills: form.skills.split(",").map((s) => s.trim().toUpperCase().replace(/\s+/g, "_"))
          .filter(Boolean),
      });
      toast.success("Draft created. Publish it when you are ready.");
      setForm({ title: "", description: "", product_type: "SOFTWARE", price: "", version: "1.0",
        reference_url: "", skills: "" });
      setTab("mine");
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const types = mine?.product_types || browse?.product_types || ["SOFTWARE"];

  return (
    <div data-testid="products-page" className="space-y-8">
      <section>
        <p className="eyebrow mb-3">Creator economy</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">Create</h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-500">
          Build something inside Alexander — software, templates, designs, tools or guides. When
          another citizen acquires it, the ALEX moves to you through the Alexander economy.
        </p>
      </section>

      <nav aria-label="Creation sections" className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <button key={item.id} type="button" onClick={() => setTab(item.id)}
            data-testid={`products-tab-${item.id}`} aria-pressed={tab === item.id}
            className={cn(
              "mono rounded-full border px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] transition-colors",
              tab === item.id ? "border-gold/60 bg-gold/[0.1] text-gold-deep"
                : "border-white/10 text-slate-500 hover:border-gold/30 hover:text-slate-300"
            )}>
            {item.label}
          </button>
        ))}
      </nav>

      {loading && <InlineLoader label="Opening the creator studio…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} testId="products-error" />}

      {!loading && !error && tab === "browse" && (
        browse?.items?.length ? (
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3"
            data-testid="products-grid">
            {browse.items.map((product) => (
              <ProductCard key={product.product_id} product={product} onOpen={open} />
            ))}
          </div>
        ) : (
          <EmptyState title="No digital products published yet."
            message="Be the first creator in the Alexander world." testId="products-empty" />
        )
      )}

      {!loading && !error && tab === "mine" && mine && (
        <div className="space-y-8" data-testid="products-mine">
          <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StatTile label="Products" value={mine.summary.products} />
            <StatTile label="Published" value={mine.summary.published} />
            <StatTile label="Sales" value={mine.summary.sales} />
            <StatTile label="Creator earnings" accent
              value={`${formatAlexCompact(mine.summary.creator_earnings)} ALEX`} />
          </section>

          <Panel className="rounded-2xl" testId="products-mine-card">
            <PanelHeading eyebrow="Studio" title="Your creations" />
            {mine.products.length ? (
              <ul className="space-y-4">
                {mine.products.map((product) => (
                  <li key={product.product_id}
                    className="flex flex-wrap items-center gap-4 border-b border-white/[0.07] pb-4"
                    data-testid={`product-row-${product.product_id}`}>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm text-slate-200">{product.title}</p>
                      <p className="mono mt-1 text-[10px] uppercase tracking-[0.14em] text-slate-500">
                        {product.status} · v{product.version} · {product.sales_count} sold ·{" "}
                        {Number(product.price) === 0 ? "Free" : `${formatAlexCompact(product.price)} ALEX`}
                      </p>
                    </div>
                    {product.status !== "PUBLISHED" ? (
                      <GoldButton disabled={busy}
                        data-testid={`product-publish-${product.product_id}`}
                        onClick={() => act(
                          () => api.put(`/products/${product.product_id}`,
                                        { status: "PUBLISHED" }),
                          "Published to the Alexander creator market.")}>
                        Publish
                      </GoldButton>
                    ) : (
                      <QuietButton disabled={busy}
                        onClick={() => act(
                          () => api.put(`/products/${product.product_id}`,
                                        { status: "UNPUBLISHED" }),
                          "Unpublished.")}>
                        Unpublish
                      </QuietButton>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState title="You have not created anything yet."
                message="Create your first digital product to begin earning as a creator."
                testId="products-mine-empty" />
            )}
          </Panel>

          {mine.library?.length > 0 && (
            <section>
              <SectionHeading eyebrow="Library" title="Creations you acquired" />
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
                {mine.library.map((product) => (
                  <ProductCard key={product.product_id} product={product} onOpen={() => {}} />
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {tab === "create" && (
        <Panel className="max-w-2xl rounded-2xl" testId="products-create-card">
          <SectionHeading eyebrow="New creation" title="Create a digital product" />
          <form onSubmit={create} className="space-y-5">
            <div className="flex flex-wrap gap-2">
              {types.map((option) => (
                <button key={option} type="button"
                  onClick={() => setForm((f) => ({ ...f, product_type: option }))}
                  data-testid={`product-form-type-${option}`}
                  aria-pressed={form.product_type === option}
                  className={cn(
                    "mono rounded-full border px-3.5 py-1.5 text-[10px] uppercase tracking-[0.16em]",
                    form.product_type === option ? "border-gold/60 text-gold-deep"
                      : "border-white/10 text-slate-500"
                  )}>
                  {option.toLowerCase()}
                </button>
              ))}
            </div>
            <div className="space-y-2">
              <Label htmlFor="product-title" className="eyebrow">Title</Label>
              <Input id="product-title" value={form.title} maxLength={120} required
                data-testid="product-form-title" className="h-11"
                onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="product-description" className="eyebrow">Description</Label>
              <Textarea id="product-description" value={form.description} maxLength={2000}
                data-testid="product-form-description" className="min-h-[110px]"
                onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))} />
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="product-price" className="eyebrow">Price in ALEX</Label>
                <Input id="product-price" value={form.price} inputMode="numeric"
                  placeholder="0" data-testid="product-form-price" className="h-11"
                  onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))} />
                {form.price && (
                  <p className="mono text-[10px] text-slate-500">
                    {formatAlex(form.price.replace(/\D/g, "") || 0)} ALEX
                  </p>
                )}
              </div>
              <div className="space-y-2">
                <Label htmlFor="product-version" className="eyebrow">Version</Label>
                <Input id="product-version" value={form.version} maxLength={16}
                  data-testid="product-form-version" className="h-11"
                  onChange={(e) => setForm((f) => ({ ...f, version: e.target.value }))} />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="product-reference" className="eyebrow">Reference link (optional)</Label>
              <Input id="product-reference" value={form.reference_url} maxLength={500}
                placeholder="https://" data-testid="product-form-reference" className="h-11"
                onChange={(e) => setForm((f) => ({ ...f, reference_url: e.target.value }))} />
              <p className="text-[10px] leading-relaxed text-slate-600">
                Alexander stores your reference and version information only. Nothing you submit is
                ever executed — buyers receive access, not a running program.
              </p>
            </div>
            <div className="space-y-2">
              <Label htmlFor="product-skills" className="eyebrow">Skills (comma separated)</Label>
              <Input id="product-skills" value={form.skills} data-testid="product-form-skills"
                placeholder="software development, ai" className="h-11"
                onChange={(e) => setForm((f) => ({ ...f, skills: e.target.value }))} />
            </div>
            <GoldButton type="submit" disabled={busy} data-testid="product-form-submit">
              {busy ? "Creating…" : "Create draft"}
            </GoldButton>
          </form>
        </Panel>
      )}
    </div>
  );
}
