import { useEffect, useState } from "react";

export function SoundButton() {
  const [audio, setAudio] = useState<Blob | null>(null);
  const [audioUrl, setAudioUrl] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!audio) {
      setAudioUrl("");
      return;
    }
    const url = URL.createObjectURL(audio);
    setAudioUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [audio]);

  async function startApiWork() {
    setPending(true);
    setError("");
    setAudio(null);
    try {
      const response = await fetch("/api/demo/play", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "audio/wav" },
        body: JSON.stringify({ sound_type: "laser_beam" }),
      });
      if (!response.ok) {
        throw new Error(`音データを取得できませんでした（HTTP ${response.status}）`);
      }
      const wav = await response.blob();
      if (wav.type !== "audio/wav") {
        throw new Error("WAV形式のレスポンスが必要です");
      }
      setAudio(wav);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "通信に失敗しました");
    } finally {
      setPending(false);
    }
  }

  return (
    <div>
      <button type="button" onClick={startApiWork} disabled={pending}>
        {pending ? "音を生成中…" : "レーザー音を生成"}
      </button>
      {error && <p role="alert">{error}</p>}
      {audio && audioUrl && (
        <audio aria-label="生成したレーザー音" controls src={audioUrl} />
      )}
    </div>
  );
}
