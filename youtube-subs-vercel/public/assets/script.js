const $ = (q) => document.querySelector(q);

function showAlert(msg, type = "info") {
  const el = $("#alert");
  el.classList.remove("hidden", "bg-green-100", "bg-red-100", "bg-blue-100", "text-green-800", "text-red-800", "text-blue-800");
  if (type === "success") {
    el.classList.add("bg-green-100", "text-green-800");
  } else if (type === "error") {
    el.classList.add("bg-red-100", "text-red-800");
  } else {
    el.classList.add("bg-blue-100", "text-blue-800");
  }
  el.textContent = msg;
  setTimeout(() => { el.classList.add("hidden"); }, 5000);
}

async function checkLanguages() {
  const url = $("#url").value.trim();
  if (!url) return showAlert("Please enter a YouTube URL or video ID.", "error");
  showAlert("Fetching available languages...", "info");
  try {
    const res = await fetch(`/api/languages?url=${encodeURIComponent(url)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to get languages");
    const langSel = $("#lang");
    langSel.innerHTML = "";
    if (data.languages.length === 0) {
      showAlert("No subtitles available for this video.", "error");
      return;
    }
    data.languages.forEach(l => {
      const opt = document.createElement("option");
      opt.value = l.language_code;
      opt.textContent = `${l.language} (${l.language_code})${l.is_generated ? " [auto]" : ""}`;
      langSel.appendChild(opt);
    });
    showAlert(`Found ${data.languages.length} language(s). Select one to preview.`,"success");
    const firstLang = data.languages[0].language_code;
    langSel.value = firstLang;
    await previewTranscript(url, firstLang);
  } catch (e) {
    showAlert(e.message, "error");
  }
}

async function previewTranscript(url, lang) {
  try {
    const res = await fetch(`/api/transcript?url=${encodeURIComponent(url)}&lang=${encodeURIComponent(lang)}&fmt=txt`);
    if (!res.ok) {
      let msg = "Failed to fetch transcript preview.";
      try { const data = await res.text(); msg = data || msg; } catch(e){}
      throw new Error(msg);
    }
    const txt = await res.text();
    $("#preview").value = txt;
  } catch (e) {
    showAlert(e.message, "error");
  }
}

async function downloadNow() {
  const url = $("#url").value.trim();
  const lang = $("#lang").value;
  const fmt = $("#fmt").value;
  if (!url) return showAlert("Please enter a YouTube URL or video ID.", "error");
  try {
    const dlUrl = `/api/transcript?url=${encodeURIComponent(url)}&lang=${encodeURIComponent(lang)}&fmt=${encodeURIComponent(fmt)}`;
    const res = await fetch(dlUrl);
    let filename = `subtitle.${fmt}`;
    if (!res.ok) {
      let msg = await res.text();
      throw new Error(msg || "Download failed");
    }
    const blob = await res.blob();
    const cd = res.headers.get("content-disposition") || "";
    const match = cd.match(/filename="([^"]+)"/i);
    if (match) filename = match[1];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(a.href);
    showAlert("Downloaded successfully.","success");
  } catch (e) {
    showAlert(e.message, "error");
  }
}

$("#checkLangs").addEventListener("click", checkLanguages);
$("#download").addEventListener("click", downloadNow);
$("#lang").addEventListener("change", () => {
  const url = $("#url").value.trim();
  const lang = $("#lang").value;
  if (url && lang) previewTranscript(url, lang);
});
