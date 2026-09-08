import { Link } from "react-router-dom";
import { MapPin } from "lucide-react";
import { StatusBadge } from "@/components/alexander/StatusBadge";
import { formatAlex, formatAlexCompact } from "@/lib/format";

const typeLabel = (value) => String(value || "").replace(/_/g, " ");

export const AssetCard = ({ asset }) => {
  const price = asset.listing?.price || asset.current_value;
  return (
    <Link to={`/market/asset/${asset.asset_id}`} data-testid={`asset-card-${asset.asset_code}`}
      className="group block overflow-hidden rounded-lg border border-white/[0.07] bg-[rgba(18,18,26,0.6)] transition-all duration-300 hover:-translate-y-1 hover:border-gold/30">
      <div className="relative h-44 overflow-hidden bg-surface">
        {asset.media?.primary_image ? (
          <img src={asset.media.primary_image} alt={asset.name}
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
        ) : (
          <div className="grid h-full place-items-center text-gold/40">
            <span className="display text-2xl">A</span>
          </div>
        )}
        <span className="mono absolute left-3 top-3 rounded-full border border-white/10 bg-black/60 px-3 py-1 text-[10px] uppercase tracking-[0.16em] text-slate-300">
          {typeLabel(asset.asset_type)}
        </span>
        {asset.owned_by_viewer && (
          <span className="mono absolute right-3 top-3 rounded-full border border-gold/40 bg-black/60 px-3 py-1 text-[10px] uppercase tracking-[0.16em] text-gold-light">
            Yours
          </span>
        )}
      </div>

      <div className="p-5">
        <h3 className="display text-base text-slate-100">{asset.name}</h3>
        <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-500">
          <MapPin className="h-3 w-3" aria-hidden="true" />
          {asset.location?.city}
          {asset.location?.country ? `, ${asset.location.country}` : ""}
        </p>

        <div className="mt-5 flex items-end justify-between gap-3">
          <div>
            <p className="mono text-sm text-gold-light" data-testid={`asset-price-${asset.asset_code}`}>
              {formatAlex(price)} <span className="text-[10px] text-gold/70">ALEX</span>
            </p>
            <p className="mono mt-1 text-[10px] uppercase tracking-[0.16em] text-slate-600">
              {formatAlexCompact(price)} ALEX
            </p>
          </div>
          <StatusBadge status={asset.status} testId={`asset-status-${asset.asset_code}`} />
        </div>

        <p className="mono mt-4 text-[10px] uppercase tracking-[0.16em] text-slate-600">
          {asset.is_primary_market ? "Offered by Alexander" : `Owned by ${asset.owner_alexander_id}`}
        </p>
      </div>
    </Link>
  );
};
