import { Env, json, userFrom } from "../_shared";

export const onRequestPost: PagesFunction<Env> = async ({ request, env }) => {
  const user = await userFrom(request, env);
  if (!user) return json({ error: "Sesi tidak valid. Silakan masuk kembali." }, 401);
  const form = await request.formData();
  const file = form.get("file");
  if (!(file instanceof File) || file.type !== "audio/wav") return json({ error: "Audio harus dikirim sebagai WAV." }, 415);
  if (file.size < 44 || file.size > 10 * 1024 * 1024) return json({ error: "Ukuran audio WAV harus di bawah 10 MB." }, 413);
  const header = new Uint8Array(await file.slice(0, 44).arrayBuffer());
  const view = new DataView(header.buffer);
  const isWav = String.fromCharCode(...header.slice(0, 4)) === "RIFF" && String.fromCharCode(...header.slice(8, 12)) === "WAVE";
  const channels = view.getUint16(22, true), sampleRate = view.getUint32(24, true), bits = view.getUint16(34, true);
  if (!isWav || channels !== 1 || sampleRate !== 22050 || bits !== 16) return json({ error: "Format audio harus WAV mono 16-bit dengan sample rate 22.050 Hz." }, 400);
  const key = "voice-references/" + user.id + "/reference.wav";
  await env.MEDIA_BUCKET.put(key, file.stream(), { httpMetadata: { contentType: "audio/wav", cacheControl: "private, no-store" }, customMetadata: { userId: user.id, purpose: "nvidia-zero-shot-voice-reference", sampleRate: String(sampleRate), channels: String(channels), bitsPerSample: String(bits) } });
  return json({ success: true, key, size: file.size }, 201);
};
