const modeBtns = document.querySelectorAll(".mode-btn");
const targetPanel = document.getElementById("target-panel");
const urlInput = document.getElementById("target-url");
const sendBtn = document.getElementById("send-url-btn");
const statusEl = document.getElementById("url-status");

let activeMode = "normal";

// Ganti mode & kunci konteks di backend
modeBtns.forEach((btn) => {
  btn.addEventListener("click", async () => {
    const mode = btn.dataset.mode;
    activeMode = mode;

    modeBtns.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    if (mode === "normal") {
      targetPanel.classList.add("hidden");
      statusEl.textContent = "";
    } else {
      targetPanel.classList.remove("hidden");
      statusEl.textContent = `Mengaktifkan mode ${mode}...`;
    }

    try {
      const res = await fetch("/api/set_mode", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode })
      });
      const data = await res.json();
      if (mode !== "normal") {
        statusEl.textContent = data.ok
          ? `Mode ${data.mode} aktif (konteks terkunci)`
          : (data.error || "Gagal ganti mode");
      }
    } catch (err) {
      if (mode !== "normal") statusEl.textContent = "Server error";
    }
  });
});

// Kirim Target URL ke workspace aktif
async function setTarget() {
  const url = urlInput.value.trim();
  if (!url) {
    statusEl.textContent = "URL kosong!";
    return;
  }

  const workspace = activeMode === "normal" ? "bug_hunter" : activeMode;
  statusEl.textContent = "Menyimpan...";
  try {
    const res = await fetch("/api/set_target", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, workspace })
    });
    const data = await res.json();
    statusEl.textContent = data.ok
      ? `Tersimpan ke ${workspace}!`
      : (data.error || "Gagal");
  } catch (err) {
    statusEl.textContent = "Server error";
  }
}

sendBtn.addEventListener("click", setTarget);
urlInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") setTarget();
});