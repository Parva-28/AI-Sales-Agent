/**
 * Live loudness for the call waveform.
 *
 * Reads whatever real audio the page actually has: the microphone stream while
 * the prospect speaks, and the agent's spoken reply while it plays back. When
 * neither is measurable — the browser speech-synthesis and speech-recognition
 * fallbacks expose no signal to Web Audio — `level()` returns null and the
 * waveform falls back to its plain loop rather than inventing movement.
 */
export class AudioLevelMeter {
  private ctx: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private buf = new Uint8Array(0);
  private sources = new Set<AudioNode>();
  private elementSrc: AudioNode | null = null;

  private ensure(): AnalyserNode | null {
    if (this.analyser) return this.analyser;
    const Ctor: typeof AudioContext | undefined =
      window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctor) return null;
    try {
      this.ctx = new Ctor();
      this.analyser = this.ctx.createAnalyser();
      this.analyser.fftSize = 512;
      this.buf = new Uint8Array(this.analyser.fftSize);
      return this.analyser;
    } catch {
      return null;
    }
  }

  /** Call from a click handler; browsers start audio contexts suspended. */
  resume() {
    this.ctx?.resume().catch(() => undefined);
  }

  /** The prospect's microphone. Never connected to the output — that would echo. */
  attachStream(stream: MediaStream) {
    const analyser = this.ensure();
    if (!analyser || !this.ctx) return;
    try {
      const src = this.ctx.createMediaStreamSource(stream);
      src.connect(analyser);
      this.sources.add(src);
      this.resume();
    } catch {
      /* no meter for this turn; playback is unaffected */
    }
  }

  /**
   * The agent's reply. Routing an element through Web Audio silences its normal
   * output, so this reconnects it to the speakers — and on any failure leaves
   * the element completely alone, because losing the meter is survivable and
   * losing the agent's voice is not.
   */
  attachElement(el: HTMLMediaElement) {
    const analyser = this.ensure();
    if (!analyser || !this.ctx) return;
    try {
      // One reply per turn: drop the previous turn's node rather than stacking them.
      if (this.elementSrc) {
        try {
          this.elementSrc.disconnect();
        } catch {
          /* already gone */
        }
        this.sources.delete(this.elementSrc);
      }
      const src = this.ctx.createMediaElementSource(el);
      src.connect(analyser);
      src.connect(this.ctx.destination);
      this.elementSrc = src;
      this.sources.add(src);
      this.resume();
    } catch {
      /* element keeps playing through its own output path */
    }
  }

  /** RMS of the current window, 0..1, or null when nothing measurable is attached. */
  level(): number | null {
    if (!this.analyser || this.sources.size === 0) return null;
    this.analyser.getByteTimeDomainData(this.buf);
    let sum = 0;
    for (let i = 0; i < this.buf.length; i++) {
      const v = (this.buf[i] - 128) / 128;
      sum += v * v;
    }
    const rms = Math.sqrt(sum / this.buf.length);
    // Speech RMS rarely passes ~0.3, so map that to a full-amplitude wave.
    return Math.min(1, rms / 0.3);
  }

  close() {
    this.sources.forEach((s) => {
      try {
        s.disconnect();
      } catch {
        /* already torn down */
      }
    });
    this.sources.clear();
    this.elementSrc = null;
    this.analyser = null;
    this.ctx?.close().catch(() => undefined);
    this.ctx = null;
  }
}
