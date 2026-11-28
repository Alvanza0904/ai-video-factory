import { Env, json } from "../_shared";

type JobManifest = {
  jobId?: string;
  userId?: string;
  expires?: string;
  signature?: string;
  vehicleAssetKey?: string | null;
};

export const onRequestGet: PagesFunction<Env> = async ({ request, env }) => {
  const url = new URL(request.url);
  const jobId = url.searchParams.get("job_id") || "";
  const userId = url.searchParams.get("user_id") || "";
  const expires = url.searchParams.get("expires") || "";
  const signature = url.searchParams.get("signature") || "";
  const key = url.searchParams.get("key") || "";

  if (!jobId || !userId || !/^\d{10,}$/.test(expires) || Number(expires) < Math.floor(Date.now() / 1000) || !/^[0-9a-f-]{36}$/i.test(jobId)) {
    return json({ error: "Tautan foto kendaraan tidak valid atau kedaluwarsa." }, 403);
  }

  // Bind the download to the exact manifest created for this job. This avoids
  // recomputing a signature from a possibly rotated Pages secret mid-render.
  const manifestObject = await env.MEDIA_BUCKET.get(`private-jobs/${jobId}/manifest.json`);
  if (!manifestObject) return json({ error: "Manifest job tidak ditemukan saat mengambil foto." }, 404);
  const manifest = await manifestObject.json<JobManifest>();
  if (manifest.jobId !== jobId || manifest.userId !== userId || manifest.expires !== expires ||
      !manifest.signature || manifest.signature !== signature || manifest.vehicleAssetKey !== key) {
    return json({ error: "Foto tidak cocok dengan manifest job ini." }, 403);
  }
  if (!key.startsWith("vehicle-assets/" + userId + "/") || key.includes("..")) {
    return json({ error: "Lokasi foto kendaraan tidak diizinkan." }, 403);
  }

  const object = await env.MEDIA_BUCKET.get(key);
  if (!object) return json({ error: "Foto kendaraan tidak ditemukan di library." }, 404);
  const headers = new Headers();
  object.writeHttpMetadata(headers);
  headers.set("Cache-Control", "private, no-store");
  headers.set("X-Content-Type-Options", "nosniff");
  return new Response(object.body, { headers });
};
