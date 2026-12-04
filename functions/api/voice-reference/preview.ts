import { Env, json, userFrom } from "../_shared";

export const onRequestGet: PagesFunction<Env> = async ({ request, env }) => {
  const user = await userFrom(request, env);
  if (!user) return json({ error: "Sesi tidak valid." }, 401);
  const key = "voice-references/" + user.id + "/reference.wav";
  const object = await env.MEDIA_BUCKET.get(key);
  if (!object) return json({ error: "Belum ada referensi suara." }, 404);
  return new Response(object.body, { headers: { "Content-Type": "audio/wav", "Content-Length": String(object.size), "Cache-Control": "private, no-store", "Content-Disposition": 'inline; filename="voice-reference.wav"' } });
};
