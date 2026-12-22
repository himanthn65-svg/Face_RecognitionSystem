/* ============================================================
   live-attendance.js : click Mark Attendance -> camera opens ->
   blink once -> frames are verified by the backend -> marked.
   Shared by HOD, Staff and Student dashboards.
   ============================================================ */
(function () {
  const liveBtn = document.getElementById("live-mark-btn");
  const video = document.getElementById("camera-video");
  if (!liveBtn || !video) return;

  // hide the old Start / Stop buttons (their code stays but is never used)
  ["start-camera-btn", "stop-camera-btn", "mark-attendance-btn"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.style.display = "none";
  });

  const LABEL = "Mark Attendance";
  const MAX_MS = 30000;      // give up after 30 seconds without a blink
  const GRAB_WIDTH = 480;    // frame size sent to the backend
  const CLOSED_RATIO = 0.72; // eye counts as closed below 72% of its open size

  let faceMesh = null;
  let lastEar = null;
  let stream = null;
  let active = false;
  let marked = false;
  const grabCanvas = document.createElement("canvas");

  const RIGHT_EYE = [33, 160, 158, 133, 153, 144];
  const LEFT_EYE = [362, 385, 387, 263, 373, 380];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

  function eyeRatio(lm, ids) {
    const p = ids.map((i) => lm[i]);
    return (dist(p[1], p[5]) + dist(p[2], p[4])) / (2 * dist(p[0], p[3]));
  }

  function median(arr) {
    const s = arr.slice().sort((a, b) => a - b);
    return s[Math.floor(s.length / 2)];
  }

  async function ensureFaceMesh() {
    if (faceMesh) return;
    if (typeof FaceMesh === "undefined") throw new Error("MediaPipe not loaded");
    const fm = new FaceMesh({
      locateFile: (f) => `https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/${f}`,
    });
    fm.setOptions({ maxNumFaces: 1, refineLandmarks: false, minDetectionConfidence: 0.5, minTrackingConfidence: 0.5 });
    fm.onResults((r) => {
      const lm = r.multiFaceLandmarks && r.multiFaceLandmarks[0];
      lastEar = lm ? (eyeRatio(lm, RIGHT_EYE) + eyeRatio(lm, LEFT_EYE)) / 2 : null;
    });
    await fm.initialize();
    faceMesh = fm;
  }

  function grab() {
    const w = video.videoWidth, h = video.videoHeight;
    const s = Math.min(1, GRAB_WIDTH / w);
    grabCanvas.width = Math.round(w * s);
    grabCanvas.height = Math.round(h * s);
    grabCanvas.getContext("2d").drawImage(video, 0, 0, grabCanvas.width, grabCanvas.height);
    return new Promise((res) => grabCanvas.toBlob(res, "image/jpeg", 0.9));
  }

  function setBtn() {
    if (marked) {
      liveBtn.disabled = true;
      liveBtn.textContent = "Attendance marked for today";
    } else if (window.__offDay) {
      liveBtn.disabled = true;
      liveBtn.textContent = LABEL;
    } else {
      liveBtn.disabled = false;
      liveBtn.textContent = active ? "Cancel" : LABEL;
    }
  }

  function stopLive() {
    active = false;
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    video.srcObject = null;
    setBtn();
  }

  function endLive(text, type) {
    stopLive();
    setStatus(text, type);
  }

  // pick 3 open frames, up to 2 closed frames, 3 open frames after the blink
  function pickFrames(buf) {
    const firstC = buf.findIndex((f) => f.closed);
    let lastC = -1;
    buf.forEach((f, i) => { if (f.closed) lastC = i; });
    if (firstC < 1) return null;
    const pre = buf.slice(0, firstC).filter((f) => !f.closed).slice(-3);
    const closed = buf.slice(firstC, lastC + 1).filter((f) => f.closed)
      .sort((a, b) => a.ear - b.ear).slice(0, 2).sort((a, b) => a.idx - b.idx);
    const post = buf.slice(lastC + 1).filter((f) => !f.closed).slice(0, 3);
    if (pre.length < 3 || post.length < 3 || !closed.length) return null;
    return pre.concat(closed, post).map((f) => f.blob);
  }

  async function submit(blobs) {
    setStatus("Verifying your face...", "");
    const fd = new FormData();
    blobs.forEach((b, i) => fd.append("frames", b, `frame${i}.jpg`));
    try {
      const res = await apiRequest("/attendance/mark-live", { method: "POST", body: fd, isFormData: true });
      marked = true;
      endLive(res.already_marked ? "Attendance already marked for today." : "Attendance marked successfully.", "success");
      if (typeof loadAttendanceHistory === "function") loadAttendanceHistory();
    } catch (err) {
      endLive(err.message + " Click Mark Attendance to try again.", "error");
    }
  }

  async function scanLoop() {
    const t0 = Date.now();
    const buf = [];
    const calib = [];
    let baseline = 0, closedSeen = false, openAfter = 0, idx = 0;

    while (active) {
      if (Date.now() - t0 > MAX_MS) {
        endLive("Time is up. Click Mark Attendance and blink once.", "error");
        return;
      }
      if (!video.videoWidth) { await sleep(100); continue; }

      try { await faceMesh.send({ image: video }); } catch (e) { await sleep(150); continue; }
      if (!active) return;

      const ear = lastEar;
      if (ear === null) {
        setStatus("Face not visible. Look straight at the camera.", "error");
        await sleep(120);
        continue;
      }
      setStatus("Look at the camera and blink once.", "");

      let closed = false;
      if (calib.length < 6) {
        calib.push(ear);
        baseline = median(calib);
      } else {
        closed = ear < baseline * CLOSED_RATIO;
        if (!closed) baseline = baseline * 0.95 + ear * 0.05;
      }

      const blob = await grab();
      if (!active) return;
      buf.push({ idx: idx++, blob, closed, ear });
      if (buf.length > 40) buf.shift();

      if (closed) {
        closedSeen = true;
        openAfter = 0;
      } else if (closedSeen) {
        openAfter++;
        if (openAfter >= 3) {
          const frames = pickFrames(buf);
          if (frames) { await submit(frames); return; }
          closedSeen = false;
          openAfter = 0;
          buf.length = 0;
          setStatus("Blink once more, keeping your face in the circle.", "");
        }
      }
      await sleep(60);
    }
  }

  async function startLive() {
    if (active || marked || window.__offDay) return;
    active = true;
    setBtn();

    setStatus("Loading face detection...", "");
    try {
      await ensureFaceMesh();
    } catch (e) {
      active = false; setBtn();
      setStatus("Could not load blink detection. Check your internet connection and try again.", "error");
      return;
    }
    if (!active) return;

    setStatus("Allow camera access when your browser asks.", "");
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 640 } },
        audio: false,
      });
    } catch (e) {
      active = false; setBtn();
      setStatus("Camera permission is needed to mark attendance.", "error");
      return;
    }
    if (!active) { stream.getTracks().forEach((t) => t.stop()); stream = null; return; }

    video.srcObject = stream;
    video.style.transform = "scaleX(-1)"; // mirror view, like a selfie
    try { await video.play(); } catch (e) { /* autoplay handles it */ }
    await scanLoop();
  }

  async function refresh() {
    try {
      const t = await apiRequest("/attendance/today-status");
      marked = !!t.marked;
    } catch (e) { /* ignore */ }
    setBtn();
  }

  liveBtn.addEventListener("click", () => {
    if (active) endLive("Camera closed.", "");
    else startLive();
  });

  // run the "marked today / holiday" check every time the Attendance page opens
  if (typeof checkOffDay === "function") {
    const oldCheck = checkOffDay;
    checkOffDay = async function () {
      await oldCheck();
      await refresh();
    };
  }
  // close the camera when leaving the Attendance page
  if (typeof stopCamera === "function") {
    const oldStop = stopCamera;
    stopCamera = function () {
      oldStop();
      stopLive();
    };
  }

  refresh();
})();