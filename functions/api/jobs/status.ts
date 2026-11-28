import { Env, json, supabase, userFrom, signJob, dispatchToken } from "../_shared";

export const onRequestGet: PagesFunction<Env> = async ({ request, env }) => {
  const user = await userFrom(request, env);
  if (!user) return json({ error: "Sesi tidak valid." }, 401);
  const jobId = new URL(request.url).searchParams.get("job_id") || "";
  if (!jobId) return json({ error: "Job ID wajib diisi." }, 400);
  const result = await supabase(request, env, `/rest/v1/editing_jobs?id=eq.${encodeURIComponent(jobId)}&user_id=eq.${user.id}&select=id,status,progress,error_message,genre,target_duration,blueprint,created_at`);
  const rows = await result.json() as Array<Record<string, unknown>>;
  if (!result.ok || !rows.length) return json({ error: "Job tidak ditemukan." }, 404);
  const job = rows[0];
  if (job.status !== "completed" && job.status !== "failed" && job.status !== "cancelled") {
    // A cancelled GitHub Actions run does not execute the workflow's failure step.
    // Reconcile the DB state from the workflow run name so the dashboard cannot
    // remain stuck at the initial 5% forever.
    const ghToken = dispatchToken(env);
    if (ghToken) {
      try {
        const runsResponse = await fetch("https://api.github.com/repos/Alvanza0904/ai-video-factory/actions/workflows/education-animation.yml/runs?per_page=100", {
          headers: { Authorization: "Bearer " + ghToken, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "AI-Animated-Education-Factory" }
        });
        if (runsResponse.ok) {
          const payload = await runsResponse.json() as { workflow_runs?: Array<{ display_title?: string; name?: string; status?: string; conclusion?: string }> };
          const expectedTitle = "Education Animation - " + jobId;
          const run = (payload.workflow_runs || []).find(item => item.display_title === expectedTitle || item.name === expectedTitle);
          if (run?.status === "completed" && run.conclusion && run.conclusion !== "success") {
            const cancelled = run.conclusion === "cancelled";
            const message = cancelled
              ? "Proses render dibatalkan oleh GitHub Actions sebelum video selesai. Silakan jalankan render baru."
              : run.conclusion === "timed_out"
                ? "Render melewati batas waktu GitHub Actions. Kurangi beban render lalu coba lagi."
                : "Render berhenti dengan status " + run.conclusion + ". Silakan coba lagi.";
            const nextStatus = cancelled ? "cancelled" : "failed";
            const reconciled = await supabase(request, env, "/rest/v1/editing_jobs?id=eq." + jobId + "&user_id=eq." + user.id, {
              method: "PATCH", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ status: nextStatus, progress: 0, error_message: message })
            });
            if (reconciled.ok) { job.status = nextStatus; job.progress = 0; job.error_message = message; }
          }
        }
      } catch { /* Keep the current state if GitHub is temporarily unavailable. */ }
    }
    if (job.status !== "completed" && job.status !== "failed" && job.status !== "cancelled") {
    const failureKey = `users/${user.id}/renders/${jobId}.failure.json`;
    const failureObject = await env.MEDIA_BUCKET.get(failureKey);
    if (failureObject) {
      const failure = await failureObject.json() as { message?: string };
      const message = (failure.message || "AI editing gagal.").slice(0, 500);
      const failed = await supabase(request, env, `/rest/v1/editing_jobs?id=eq.${jobId}&user_id=eq.${user.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: "failed", progress: 0, error_message: message }) });
      if (failed.ok) { job.status = "failed"; job.error_message = message; }
    }
    }
  }
  if (job.status !== "completed" && job.status !== "failed" && job.status !== "cancelled") {
    const key = `users/${user.id}/renders/${jobId}.mp4`;
    const object = await env.MEDIA_BUCKET.head(key);
    if (object) {
      const existing = await supabase(request, env, `/rest/v1/render_outputs?job_id=eq.${jobId}&select=id`);
      const existingRows = await existing.json() as unknown[];
      let outputOk = existing.ok;
      if (outputOk && !existingRows.length) {
        const outputRes = await supabase(request, env, "/rest/v1/render_outputs", {
          method: "POST",
          headers: { "Content-Type": "application/json", Prefer: "return=minimal" },
          body: JSON.stringify({ job_id: jobId, user_id: user.id, r2_key: key, filename: "ai-video-factory-" + jobId + ".mp4", size_bytes: object.size, content_type: "video/mp4", width: 1080, height: 1920 })
        });
        outputOk = outputRes.ok;
      }
      const update = await supabase(request, env, `/rest/v1/editing_jobs?id=eq.${jobId}&user_id=eq.${user.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: "completed", progress: 100 }) });
      if (outputOk && update.ok) { job.status = "completed"; job.progress = 100; }
    }
  }
  let outputUrl: string | null = null;
  if (job.status === "completed") {
    const expires = String(Math.floor(Date.now() / 1000) + 3600);
    const signature = await signJob(env, jobId, user.id, expires);
    const query = new URLSearchParams({ job_id: jobId, user_id: user.id, expires, signature });
    outputUrl = "/api/jobs/output?" + query.toString();
  }
  return json({ job, outputUrl });
};
