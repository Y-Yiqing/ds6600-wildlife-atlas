// Read a single, verified recording from the public MammAlps v3 archive.
// Each entry is a raw-deflate stream inside the ZIP. The media stays in the visitor's browser.
(() => {
  const archive = "https://zenodo.org/api/records/15588220/files/mammalps_v1.zip/content";
  let active;
  const crcTable = Uint32Array.from({length: 256}, (_, value) => {
    for (let bit = 0; bit < 8; bit++) {
      value = value & 1 ? (value >>> 1) ^ 0xedb88320 : value >>> 1;
    }
    return value >>> 0;
  });

  async function range(start, length, signal) {
    const response = await fetch(archive, {
      headers: {Range: `bytes=${start}-${start + length - 1}`},
      signal,
      credentials: "omit",
    });
    if (response.status !== 206) {
      await response.body?.cancel();
      throw new Error("The archive did not return the requested range.");
    }
    return response;
  }

  function release() {
    if (!active) return;
    active.request.abort();
    if (active.url) URL.revokeObjectURL(active.url);
    active = undefined;
  }

  async function load(button, figure) {
    release();
    const request = new AbortController();
    const item = {figure, request};
    active = item;
    const status = figure.querySelector('[role="status"]');
    const video = figure.querySelector("video");
    button.disabled = true;
    try {
      if (!window.DecompressionStream) throw new Error("Unsupported browser.");
      const inflate = new DecompressionStream("deflate-raw");
      const {recording, offset, compressed, size, crc} = figure.dataset;
      const [site, camera] = recording.split("_");
      const path = `raw_videos/${site}/${camera}/${recording}.mp4`;
      status.textContent = "Loading this recording from Zenodo…";
      const header = await (await range(+offset, 30 + path.length, request.signal)).arrayBuffer();
      const view = new DataView(header);
      if (view.getUint32(0, true) !== 0x04034b50 || view.getUint16(8, true) !== 8 ||
          view.getUint16(26, true) !== path.length ||
          new TextDecoder().decode(header.slice(30)) !== path) {
        throw new Error("The source file does not match the release index.");
      }
      const start = +offset + 30 + path.length + view.getUint16(28, true);
      const media = await range(start, +compressed, request.signal);
      let bytes = 0;
      let checksum = 0xffffffff;
      let reported = 0;
      const verify = new TransformStream({
        transform(chunk, controller) {
          bytes += chunk.length;
          if (bytes > +size) throw new Error("Unexpected recording length.");
          for (let i = 0; i < chunk.length; i++) {
            checksum = (checksum >>> 8) ^ crcTable[(checksum ^ chunk[i]) & 255];
          }
          const percent = Math.floor(100 * bytes / +size);
          if (percent >= reported + 5 && active === item && figure.isConnected) {
            reported = percent;
            status.textContent = `Loading this recording from Zenodo… ${percent}%`;
          }
          controller.enqueue(chunk);
        },
        flush() {
          if (bytes !== +size || ((checksum ^ 0xffffffff) >>> 0) !== +crc) {
            throw new Error("The recording did not pass its archive checksum.");
          }
        },
      });
      const stream = media.body.pipeThrough(inflate).pipeThrough(verify);
      const file = await new Response(stream, {headers: {"Content-Type": "video/mp4"}}).blob();
      if (active !== item || !figure.isConnected) return;
      item.url = URL.createObjectURL(file);
      video.src = item.url;
      video.playsInline = true;
      video.hidden = false;
      button.hidden = true;
      status.textContent = "";
      video.addEventListener("error", () => {
        status.textContent = "This browser could not play the original MP4. Open the MammAlps source below.";
      }, {once: true});
      try { await video.play(); }
      catch { if (!video.error) status.textContent = "Recording ready. Press play in the video controls."; }
    } catch {
      request.abort();
      if (active !== item || !figure.isConnected) return;
      status.textContent = "Could not load the recording. Retry in a current browser, or open the MammAlps source below.";
      button.disabled = false;
    }
  }

  document.addEventListener("click", event => {
    const button = event.target.closest("button[data-load-mammalps]");
    if (button) load(button, button.closest("figure"));
  });
  new MutationObserver(() => {
    if (active && !active.figure.isConnected) release();
  }).observe(document.documentElement, {childList: true, subtree: true});
})();
