import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Breadcrumbs } from "@/components/alexander/WorldCard";
import { AssetCard } from "@/components/alexander/AssetCard";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import { api, apiMessage } from "@/lib/api";

const ENDPOINTS = {
  district: "districts",
  place: "places",
  building: "buildings",
};

/** One reusable page for districts, places and buildings. */
export default function WorldNode({ level }) {
  const { nodeId } = useParams();
  const [node, setNode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get(`/world/${ENDPOINTS[level]}/${nodeId}`);
      setNode(data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, [level, nodeId]);

  useEffect(() => { load(); }, [load]);

  if (loading) return <InlineLoader label="Opening the location record…" />;
  if (error || !node) return <ErrorState message={error} onRetry={load} testId="world-node-error" />;

  const trail = [
    { label: "Alexander", to: "/world" },
    node.country && { label: node.country.name, to: `/world/country/${node.country.code}` },
    node.city && { label: node.city.name, to: `/world/city/${node.city.code}` },
    node.district && level !== "district" && { label: node.district.name, to: `/world/district/${node.district.code}` },
    { label: node.name },
  ].filter(Boolean);

  return (
    <div data-testid={`world-${level}-page`} className="space-y-10">
      <Breadcrumbs trail={trail} />

      <section>
        <p className="eyebrow mb-3">
          {level === "place" ? String(node.place_type || "").replace(/_/g, " ") : level}
        </p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl" data-testid="world-node-name">{node.name}</h1>
        <p className="mt-3 max-w-2xl text-sm text-slate-400">{node.description}</p>
      </section>

      {(node.places?.length > 0 || node.buildings?.length > 0) && (
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          {node.places?.length > 0 && (
            <Panel testId="world-node-places">
              <PanelHeading eyebrow="Locations" title="Places" />
              <ul className="space-y-3">
                {node.places.map((p) => (
                  <li key={p.id}>
                    <a href={`/world/place/${p.code}`} className="text-sm text-slate-300 hover:text-gold-light">
                      {p.name}
                    </a>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
          {node.buildings?.length > 0 && (
            <Panel testId="world-node-buildings">
              <PanelHeading eyebrow="Structures" title="Buildings" />
              <ul className="space-y-3">
                {node.buildings.map((b) => (
                  <li key={b.id}>
                    <a href={`/world/building/${b.code}`} className="text-sm text-slate-300 hover:text-gold-light">
                      {b.name}
                    </a>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </div>
      )}

      <section>
        <p className="eyebrow mb-6">Assets here</p>
        {node.assets?.length ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="world-node-assets">
            {node.assets.map((asset) => <AssetCard key={asset.asset_id} asset={asset} />)}
          </div>
        ) : (
          <EmptyState title="No assets are placed here yet."
            message="Explore another location in the world directory."
            testId="world-node-assets-empty" />
        )}
      </section>
    </div>
  );
}
