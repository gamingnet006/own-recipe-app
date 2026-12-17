// KH: recording sound in the browser for the intake's audio source (MediaRecorder), where the browser allows the
// microphone: only over https or on the device itself.

// 10 minutes: far below the upload limit, and Whisper on a small server takes a while for each minute
export const MAX_RECORDING_SECONDS = 600;

/** Whether this browser can record here; without it the form keeps only the file choice. */
export function canRecord(): boolean {
  return globalThis.isSecureContext === true && typeof navigator.mediaDevices?.getUserMedia === "function"
    && typeof MediaRecorder !== "undefined";
}

/** The recorded pieces as one file named after its TYPE: Safari records MP4 audio, Chrome and Firefox WebM. */
export function recordingFile(chunks: Blob[], type: string): File {
  const base = type.split(";")[0]!.trim() || "audio/webm";
  const extension = base.endsWith("mp4") ? "m4a" : base.split("/")[1];
  return new File(chunks, `recording.${extension}`, { type: base });
}
