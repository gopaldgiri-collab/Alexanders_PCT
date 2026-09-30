import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Star, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage, resolveMedia } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/lib/utils";

/**
 * Profile photo gallery. Uploads reuse the existing avatar/media pipeline; the
 * primary photo IS the avatar, so every existing avatar URL keeps working.
 */
export const PhotoGalleryManager = ({ onChanged }) => {
  const { refresh } = useAuth();
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState("");
  const fileRef = useRef(null);

  const load = useCallback(async () => {
    try { const { data: d } = await api.get("/people/me/photos"); setData(d); } catch { setData(null); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const done = async (d, msg) => {
    setData(d);
    if (msg) toast.success(msg);
    await refresh();
    onChanged?.();
  };

  const upload = async (file) => {
    if (!file) return;
    setBusy("upload");
    try {
      const form = new FormData();
      form.append("file", file);
      const { data: up } = await api.post("/avatar/upload", form);
      const { data: d } = await api.post("/people/me/photos", { media_path: up.media_path });
      await done(d, "Photo added.");
    } catch (err) {
      toast.error(apiMessage(err, "That photo could not be uploaded."));
    } finally {
      setBusy("");
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const act = async (key, fn, msg) => {
    setBusy(key);
    try { const { data: d } = await fn(); await done(d, msg); }
    catch (err) { toast.error(apiMessage(err)); }
    finally { setBusy(""); }
  };

  const move = (index, delta) => {
    const ids = data.photos.map((p) => p.photo_id);
    const target = index + delta;
    if (target < 0 || target >= ids.length) return;
    [ids[index], ids[target]] = [ids[target], ids[index]];
    act("order", () => api.put("/people/me/photos/order", { photo_ids: ids }));
  };

  if (!data) return null;
  const full = data.photos.length >= data.max_photos;

  return (
    <div data-testid="photo-gallery-manager" className="space-y-4">
      {!data.storage_available && (
        <p data-testid="photo-storage-unavailable" className="rounded-2xl bg-[#f4efe5] px-4 py-3 text-[13px] text-slate-400">
          Photo uploads aren’t connected on this environment yet. Your gallery is ready and will accept photos as soon as storage is enabled — you can keep using your avatar meanwhile.
        </p>
      )}
      <div className="grid grid-cols-3 gap-3 sm:grid-cols-6">
        {data.photos.map((photo, i) => (
          <div key={photo.photo_id} data-testid={`gallery-photo-${i}`}
            className={cn("group relative aspect-[3/4] overflow-hidden rounded-2xl border-2", photo.is_primary ? "border-gold" : "border-transparent")}>
            <img src={resolveMedia(photo.url)} alt={`Profile photo ${i + 1}`} className="h-full w-full object-cover" loading="lazy" />
            {photo.is_primary && <span className="absolute left-1.5 top-1.5 rounded-full bg-gold px-2 py-0.5 text-[10px] font-semibold text-obsidian">Primary</span>}
            <div className="absolute inset-x-0 bottom-0 flex justify-between gap-1 bg-gradient-to-t from-[rgba(20,14,4,0.75)] to-transparent p-1.5 opacity-100 sm:opacity-0 sm:group-hover:opacity-100">
              <button type="button" aria-label="Move left" onClick={() => move(i, -1)} disabled={i === 0 || !!busy} className="grid h-7 w-7 place-items-center rounded-full bg-[#ffffff]/90 text-slate-200 disabled:opacity-40"><ArrowLeft className="h-3.5 w-3.5" /></button>
              {!photo.is_primary && (
                <button type="button" aria-label="Set as primary" data-testid={`gallery-primary-${i}`} disabled={!!busy}
                  onClick={() => act("primary", () => api.post(`/people/me/photos/${photo.photo_id}/primary`), "Primary photo updated.")}
                  className="grid h-7 w-7 place-items-center rounded-full bg-[#ffffff]/90 text-gold-deep"><Star className="h-3.5 w-3.5" /></button>
              )}
              <button type="button" aria-label="Remove photo" data-testid={`gallery-remove-${i}`} disabled={!!busy}
                onClick={() => act("remove", () => api.delete(`/people/me/photos/${photo.photo_id}`), "Photo removed.")}
                className="grid h-7 w-7 place-items-center rounded-full bg-[#ffffff]/90 text-rose-700"><Trash2 className="h-3.5 w-3.5" /></button>
              <button type="button" aria-label="Move right" onClick={() => move(i, 1)} disabled={i === data.photos.length - 1 || !!busy} className="grid h-7 w-7 place-items-center rounded-full bg-[#ffffff]/90 text-slate-200 disabled:opacity-40"><ArrowRight className="h-3.5 w-3.5" /></button>
            </div>
          </div>
        ))}
        {!full && (
          <button type="button" onClick={() => fileRef.current?.click()} disabled={busy === "upload" || !data.storage_available}
            data-testid="gallery-add-photo"
            className="grid aspect-[3/4] place-items-center rounded-2xl border-2 border-dashed border-gold/40 text-gold-deep transition hover:bg-gold/[0.05] disabled:cursor-not-allowed disabled:opacity-50">
            <span className="flex flex-col items-center gap-1 text-[12px] font-semibold"><Upload className="h-5 w-5" />{busy === "upload" ? "Uploading…" : "Add photo"}</span>
          </button>
        )}
      </div>
      <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={(e) => upload(e.target.files?.[0])} />
      <p className="text-[12px] text-slate-500">Up to {data.max_photos} photos · JPG, PNG or WebP up to 2 MB. Your primary photo is shown first everywhere.</p>
    </div>
  );
};
