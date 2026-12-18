import { MAX_AUDIO_BYTES, ttsEnabled, DeveloperTtsFailure } from "./authority-core.mjs";

// Allow base64 expansion plus bounded JSON metadata; never buffer unlimited bodies.
const MAX_JSON_BYTES = 4 * Math.ceil(MAX_AUDIO_BYTES / 3) + 128_000;
const ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions";

async function boundedJson(response) {
  if (!response.body) throw new Error("Gemini response body missing");
  const reader = response.body.getReader();
  const chunks = [];
  let size = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_JSON_BYTES) throw new Error("Gemini response too large");
      chunks.push(value);
    }
  } catch (error) {
    await reader.cancel().catch(() => {});
    throw error;
  } finally {
    reader.releaseLock();
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  return JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
}

export async function generateDeveloperTts(request, env, fetchImpl = fetch) {
  if (env?.TTS_ROUTE !== "developer-free" || !ttsEnabled(env)
      || request.route !== "developer-free" || request.model !== "gemini-3.8-flash-tts" || request.voice !== "Charon") {
    throw new DeveloperTtsFailure("developer_disabled");
  }
  // The project must remain unbilled in Google AI Studio; an API key alone
  // cannot demonstrate free-tier eligibility. The owner verifies this before enabling.
  let response;
  try {
    response = await fetchImpl(ENDPOINT, {
    method:"POST", redirect:"error",
    headers:{"Content-Type":"application/json", "x-goog-api-key":env.GEMINI_API_KEY},
    body:JSON.stringify({
      model:request.model,
      input:[{type:"user_input", content:[{
        type:"text", text:request.text,
        annotations:[{type:"speech_metadata",style:request.style}],
      }]}],
      response_format:{type:"audio",mime_type:"audio/wav",sample_rate:24000},
      generation_config:{speech_config:[{voice:request.voice}]},
    }),
    signal:AbortSignal.timeout(90_000),
    });
  } catch {
    throw new DeveloperTtsFailure("developer_transport_error");
  }
  if (!response.ok) {
    await response.body?.cancel().catch(() => {});
    throw new DeveloperTtsFailure("developer_http_" + response.status);
  }
  let payload;
  try { payload = await boundedJson(response); }
  catch { throw new DeveloperTtsFailure("developer_invalid_json"); }
  const blocks = (Array.isArray(payload.steps) ? payload.steps : [])
    .filter(step => step?.type === "model_output" && Array.isArray(step.content))
    .flatMap(step => step.content.filter(item => item?.type === "audio"));
  if (blocks.length !== 1) throw new DeveloperTtsFailure("developer_invalid_audio");
  const block = blocks[0];
  if (block.mime_type !== "audio/wav" || typeof block.data !== "string"
      || block.data.length === 0 || block.data.length > 4*Math.ceil(MAX_AUDIO_BYTES/3)) {
    throw new DeveloperTtsFailure("developer_invalid_audio");
  }
  let raw;
  try { raw = atob(block.data); }
  catch { throw new DeveloperTtsFailure("developer_invalid_audio"); }
  if (!raw.length || raw.length > MAX_AUDIO_BYTES) throw new DeveloperTtsFailure("developer_invalid_audio");
  const audio = Uint8Array.from(raw, c => c.charCodeAt(0));
  // AuthorityService validates the exact WAV format and hash before completion.
  return {audio,mime:"audio/wav"};
}
