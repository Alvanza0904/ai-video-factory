import { Env, json, userFrom } from "../_shared";

export const onRequestGet: PagesFunction<Env> = async ({ request, env }) => {
  const user = await userFrom(request, env);
  if (!user) return json({ error: "Sesi tidak valid." }, 401);

  const prefix = "vehicle-assets/" + user.id + "/";
  const assets: Array<{
    key: string;
    brand: "JAECOO" | "OMODA";
    model: string;
    filename: string;
    size: number;
    uploadedAt: string;
  }> = [];
  let cursor: string | undefined;

  do {
    // R2 does not return custom metadata in list results unless explicitly requested.
    const page = await env.MEDIA_BUCKET.list({
      prefix,
      cursor,
      limit: 100,
      include: ["customMetadata"]
    });

    for (const object of page.objects) {
      const brand = object.customMetadata?.brand;
      const model = object.customMetadata?.model;
      if ((brand === "JAECOO" || brand === "OMODA") && model) {
        assets.push({
          key: object.key,
          brand,
          model,
          filename: object.customMetadata?.filename || object.key.split("/").pop() || "vehicle-image",
          size: object.size,
          uploadedAt: object.uploaded.toISOString()
        });
      }
    }
    cursor = page.truncated ? page.cursor : undefined;
  } while (cursor);

  assets.sort((a, b) => b.uploadedAt.localeCompare(a.uploadedAt));
  return json({ assets });
};
