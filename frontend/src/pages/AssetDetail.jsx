import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, MapPin } from "lucide-react";
import { Panel, PanelHeading, FieldRow } from "@/components/alexander/Panel";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { FormError } from "@/components/alexander/FormError";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { api, apiMessage } from "@/lib/api";
import { formatAlex, formatDateTime } from "@/lib/format";
import { useAuth } from "@/context/AuthContext";
import { toast } from "sonner";

const digitsOnly = (value) => value.replace(/[^0-9]/g, "");
const label = (value) => String(value || "").replace(/_/g, " ");

const safeRemaining = (available, price) => {
  try {
    const remaining = BigInt(digitsOnly(String(available || "0")) || "0")
      - BigInt(digitsOnly(String(price || "0")) || "0");
    return remaining < 0n ? null : remaining.toString();
  } catch {
    return null;
  }
};

export default function AssetDetail() {
  const { assetId } = useParams();
  const navigate = useNavigate();
  const { session, refresh } = useAuth();
  const [asset, setAsset] = useState(null);
  const [wallet, setWallet] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [buyOpen, setBuyOpen] = useState(false);
  const [sellOpen, setSellOpen] = useState(false);
  const [listPrice, setListPrice] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [receipt, setReceipt] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [{ data: assetData }, { data: walletData }] = await Promise.all([
        api.get(`/assets/${assetId}`),
        api.get("/wallet"),
      ]);
      setAsset(assetData);
      setWallet(walletData);
      setListPrice(assetData.minimum_resale_price || "");
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [assetId]);

  useEffect(() => { load(); }, [load]);

  const buy = async () => {
    setBusy(true);
    setActionError("");
    try {
      const { data } = await api.post("/marketplace/orders", {
        listing_id: asset.listing.listing_id,
        idempotency_key: `${asset.listing.listing_id}:${Date.now()}`,
      });
      setReceipt(data);
      setWallet((prev) => ({ ...prev, ...data.wallet }));
      await Promise.all([refresh(), load()]);
      toast.success("Purchase complete.");
    } catch (err) {
      setActionError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const list = async () => {
    setBusy(true);
    setActionError("");
    try {
      await api.post("/marketplace/listings", {
        asset_id: asset.asset_id,
        price: digitsOnly(listPrice),
      });
      setSellOpen(false);
      await load();
      toast.success("Asset listed for sale.");
    } catch (err) {
      setActionError(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const cancelListing = async () => {
    setBusy(true);
    try {
      await api.post(`/marketplace/listings/${asset.listing.listing_id}/cancel`);
      await load();
      toast.success("Listing removed.");
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <InlineLoader label="Opening the asset record…" />;
  if (error || !asset) return <ErrorState message={error} onRetry={load} testId="asset-detail-error" />;

  const listing = asset.listing;
  const canBuy = listing && listing.status === "ACTIVE" && !asset.owned_by_viewer;
  const remaining = listing ? safeRemaining(wallet?.available, listing.price) : null;

  return (
    <div data-testid="asset-detail-page" className="space-y-8">
      <Link to="/market" data-testid="asset-back-link"
        className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.18em] text-slate-500 hover:text-gold-light">
        <ArrowLeft className="h-3 w-3" /> Back to market
      </Link>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-5">
        <div className="lg:col-span-3">
          <div className="overflow-hidden rounded-lg border border-white/[0.07]">
            {asset.media?.primary_image ? (
              <img src={asset.media.primary_image} alt={asset.name} className="h-80 w-full object-cover" />
            ) : (
              <div className="grid h-80 place-items-center bg-surface text-gold/40">
                <span className="display text-4xl">A</span>
              </div>
            )}
          </div>
          {asset.media?.gallery?.length > 0 && (
            <div className="mt-4 grid grid-cols-3 gap-4" data-testid="asset-gallery">
              {asset.media.gallery.map((src) => (
                <img key={src} src={src} alt={`${asset.name} view`}
                  className="h-24 w-full rounded-md border border-white/[0.06] object-cover" />
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-2">
          <Panel testId="asset-summary-card">
            <p className="eyebrow mb-3">{label(asset.category)} · {label(asset.asset_type)}</p>
            <h1 className="display text-2xl text-slate-100 sm:text-3xl">{asset.name}</h1>
            <p className="mt-3 flex items-center gap-1.5 text-sm text-slate-400">
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              {asset.location?.city}{asset.location?.country ? `, ${asset.location.country}` : ""}
            </p>
            <p className="mono mt-4 text-xs text-slate-500" data-testid="asset-code">{asset.asset_code}</p>

            <div className="gold-rule my-6" />

            <p className="eyebrow mb-2">{listing ? "Listed price" : "Current valuation"}</p>
            <p className="mono text-2xl text-gold-light" data-testid="asset-price">
              {formatAlex(listing?.price || asset.current_value)} <span className="text-xs text-gold/70">ALEX</span>
            </p>
            <p className="mt-3 text-xs text-slate-500" data-testid="asset-minimum-resale">
              Minimum resale · {formatAlex(asset.minimum_resale_price)} ALEX
            </p>

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <StatusBadge status={asset.status} testId="asset-status-badge" />
              <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500">
                {asset.is_primary_market ? "Offered by Alexander" : `Owner ${asset.owner_alexander_id}`}
              </span>
            </div>

            <div className="mt-8 space-y-3">
              {canBuy && (
                <Button onClick={() => { setReceipt(null); setActionError(""); setBuyOpen(true); }}
                  data-testid="asset-buy-button"
                  className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
                  Purchase for {formatAlex(listing.price)} ALEX
                </Button>
              )}
              {asset.owned_by_viewer && !listing && (
                <Button onClick={() => { setActionError(""); setSellOpen(true); }} data-testid="asset-list-button"
                  className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
                  List for sale
                </Button>
              )}
              {asset.owned_by_viewer && listing?.status === "ACTIVE" && (
                <Button onClick={cancelListing} disabled={busy} variant="outline"
                  data-testid="asset-cancel-listing-button"
                  className="h-11 w-full rounded-full border-white/15 bg-transparent text-slate-300 hover:border-gold/40">
                  Remove listing
                </Button>
              )}
              {asset.owned_by_viewer && (
                <p className="mono text-center text-[10px] uppercase tracking-[0.18em] text-gold/70"
                  data-testid="asset-owned-badge">
                  Owned by you
                </p>
              )}
            </div>
          </Panel>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <Panel testId="asset-record-card">
          <PanelHeading eyebrow="Record" title="Asset record" description={asset.description} />
          <dl>
            <FieldRow label="Asset ID" mono value={asset.asset_code} testId="asset-record-code" />
            <FieldRow label="Category" value={label(asset.category)} testId="asset-record-category" />
            <FieldRow label="Type" value={label(asset.asset_type)} testId="asset-record-type" />
            <FieldRow label="Base value" mono value={`${formatAlex(asset.base_value)} ALEX`} testId="asset-record-base" />
            <FieldRow label="Current valuation" mono value={`${formatAlex(asset.current_value)} ALEX`} testId="asset-record-current" />
            {asset.owned_by_viewer && (
              <FieldRow label="Your acquisition price" mono testId="asset-record-acquisition"
                value={asset.acquisition_price ? `${formatAlex(asset.acquisition_price)} ALEX` : "—"} />
            )}
            <FieldRow label="Minimum resale" mono value={`${formatAlex(asset.minimum_resale_price)} ALEX`} testId="asset-record-minimum" />
            <FieldRow label="Transfers" value={String(asset.transfer_count)} testId="asset-record-transfers" />
          </dl>
          {Object.keys(asset.metadata || {}).length > 0 && (
            <dl className="mt-6" data-testid="asset-metadata">
              {Object.entries(asset.metadata).map(([key, value]) => (
                <FieldRow key={key} label={label(key)}
                  value={Array.isArray(value) ? value.join(", ") : String(value)}
                  testId={`asset-metadata-${key}`} />
              ))}
            </dl>
          )}
          <p className="mt-6 text-xs leading-relaxed text-slate-600" data-testid="asset-disclaimer">
            {asset.disclaimer}
          </p>
        </Panel>

        <Panel testId="asset-history-card">
          <PanelHeading eyebrow="Provenance" title="Ownership history" />
          {asset.ownership_history?.length ? (
            <ol className="divide-y divide-white/5">
              {asset.ownership_history.map((entry) => (
                <li key={entry.ownership_id} className="flex items-start justify-between gap-4 py-4"
                  data-testid={`ownership-entry-${entry.transfer_number}`}>
                  <div>
                    <p className="mono text-sm text-slate-200">{entry.owner_alexander_id}</p>
                    <p className="mt-1 text-xs text-slate-500">
                      Transfer #{entry.transfer_number} · {label(entry.acquisition_type)} ·{" "}
                      {formatDateTime(entry.started_at)}
                    </p>
                  </div>
                  <p className="mono text-sm text-gold-light">{formatAlex(entry.acquisition_price)}</p>
                </li>
              ))}
            </ol>
          ) : (
            <EmptyState title="No owners yet."
              message="This asset has never been sold. Its base value is the reference for the first sale."
              testId="asset-history-empty" />
          )}
        </Panel>
      </div>

      {/* Purchase confirmation */}
      <Dialog open={buyOpen} onOpenChange={(open) => { setBuyOpen(open); if (!open) setReceipt(null); }}>
        <DialogContent data-testid="asset-purchase-dialog"
          className="border-white/10 bg-[rgba(15,15,20,0.97)] backdrop-blur-xl sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="display text-xl text-slate-100">
              {receipt ? "Congratulations." : "Confirm purchase"}
            </DialogTitle>
            <DialogDescription className="text-sm text-slate-400">
              {receipt ? "This asset is now part of your holdings." : "Alexander will verify and settle this purchase server-side."}
            </DialogDescription>
          </DialogHeader>

          {receipt ? (
            <div className="space-y-5" data-testid="asset-purchase-receipt">
              <div className="rounded-lg border border-gold/25 bg-white/[0.02] p-5">
                <p className="display text-lg text-slate-100">{receipt.asset.name}</p>
                <p className="mono mt-3 text-sm text-gold-light">
                  Purchase price · {formatAlex(receipt.order.price)} ALEX
                </p>
                <p className="mono mt-1 text-sm text-slate-300">
                  Minimum resale · {formatAlex(receipt.asset.minimum_resale_price)} ALEX
                </p>
                <p className="eyebrow mb-1 mt-5">Transaction ID</p>
                <p className="mono break-all text-xs text-slate-400" data-testid="purchase-transaction-id">
                  {receipt.order.purchase_transaction_id}
                </p>
                <p className="eyebrow mb-1 mt-4">Ownership ID</p>
                <p className="mono break-all text-xs text-slate-400" data-testid="purchase-ownership-id">
                  {receipt.order.ownership_id}
                </p>
              </div>
              <Button onClick={() => { setBuyOpen(false); navigate("/assets"); }} data-testid="purchase-view-assets-button"
                className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light">
                View my assets
              </Button>
            </div>
          ) : (
            <div className="space-y-5">
              <dl className="rounded-lg border border-white/10 bg-white/[0.02] p-5">
                <FieldRow label="Asset" value={asset.name} testId="purchase-confirm-asset" />
                <FieldRow label="Price" mono value={`${formatAlex(listing?.price)} ALEX`} testId="purchase-confirm-price" />
                <FieldRow label="Your balance" mono value={`${formatAlex(wallet?.available)} ALEX`} testId="purchase-confirm-balance" />
                <FieldRow label="Remaining after" mono testId="purchase-confirm-remaining"
                  value={remaining === null ? "Insufficient balance" : `${formatAlex(remaining)} ALEX`} />
              </dl>
              <FormError message={actionError} testId="purchase-error" />
              <Button onClick={buy} disabled={busy || remaining === null} data-testid="purchase-confirm-button"
                className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
                {busy ? "Settling…" : "Confirm purchase"}
              </Button>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Listing dialog */}
      <Dialog open={sellOpen} onOpenChange={setSellOpen}>
        <DialogContent data-testid="asset-list-dialog"
          className="border-white/10 bg-[rgba(15,15,20,0.97)] backdrop-blur-xl sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="display text-xl text-slate-100">List for sale</DialogTitle>
            <DialogDescription className="text-sm text-slate-400">
              The 10% minimum resale rule is enforced by Alexander on every listing.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-5">
            <dl className="rounded-lg border border-white/10 bg-white/[0.02] p-5">
              <FieldRow label="Your acquisition price" mono testId="list-acquisition-price"
                value={asset.acquisition_price ? `${formatAlex(asset.acquisition_price)} ALEX` : "—"} />
              <FieldRow label="Minimum allowed price" mono testId="list-minimum-price"
                value={`${formatAlex(asset.minimum_resale_price)} ALEX`} />
            </dl>
            <div className="space-y-2">
              <Label htmlFor="list-price" className="text-xs uppercase tracking-[0.18em] text-slate-400">
                Listing price
              </Label>
              <Input id="list-price" inputMode="numeric" data-testid="list-price-input" value={listPrice}
                onChange={(e) => setListPrice(digitsOnly(e.target.value))}
                className="mono h-11 border-white/10 bg-white/[0.03] text-slate-100" />
              <p className="mono text-xs text-slate-500" data-testid="list-proceeds">
                Potential proceeds · {formatAlex(listPrice)} ALEX
              </p>
            </div>
            <FormError message={actionError} testId="list-error" />
            <Button onClick={list} disabled={busy} data-testid="list-confirm-button"
              className="h-11 w-full rounded-full bg-gold text-obsidian hover:bg-gold-light active:scale-95">
              {busy ? "Listing…" : "Confirm listing"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
