import { Env, json, userFrom } from "../_shared";

export const onRequestGet: PagesFunction<Env> = async ({ request, env }) => {
  const user = await userFrom(request, env);
  if (!user) return json({ error: "Sesi tidak valid." }, 401);
  const key = new URL(request.url).searchParams.get("key") || "";
  if (!key.startsWith("vehicle-assets/" + user.id + "/") || key.includes("..")) {
    return json({ error: "Aset tidak diizinkan." }, 403);
  }
  const object = await env.MEDIA_BUCKET.get(key);
  if (!object) return json({ error: "Foto tidak ditemukan." }, 404);
  const headers = new Headers();
  object.writeHttpMetadata(headers);
  headers.set("Cache-Control", "private, no-store");
  headers.set("X-Content-Type-Options", "nosniff");
  return new Response(object.body, { headers });
};
