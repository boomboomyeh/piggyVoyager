const $ = (id) => document.getElementById(id);
const PAGE_SIZE = 100;
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_BATCH_BYTES = 80 * 1024 * 1024;
const MAX_BATCH_FILES = 20;
const ALLOWED_EXTENSIONS = new Set(["jpg", "jpeg", "png", "webp", "cr2", "heic", "heif"]);

let currentPage = 0;
let hasNextPage = false;
let pollTimer = null;

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const message = (body && body.error && body.error.message) || "请求失败";
    if (res.status === 401 && path !== "/api/login") {
      showLogin();
    }
    throw new Error(message);
  }
  return body ? body.data : null;
}

function setAppError(message) {
  $("app-error").textContent = message;
}

function setUploadStatus(message) {
  $("upload-status").textContent = message;
}

function clearPoll() {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
}

function showLogin() {
  clearPoll();
  $("login-view").classList.remove("hidden");
  $("app-view").classList.add("hidden");
}

function showApp() {
  $("login-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  loadPhotos(0);
}

async function login() {
  try {
    await api("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: $("password").value }),
    });
    $("password").value = "";
    $("login-error").textContent = "";
    showApp();
  } catch (err) {
    $("login-error").textContent = err.message;
  }
}

async function logout() {
  setAppError("");
  try {
    await api("/api/logout", { method: "POST" });
    showLogin();
  } catch (err) {
    setAppError(err.message);
  }
}

function search() {
  loadPhotos(0);
}

async function loadPhotos(page = 0) {
  const keyword = $("search-input").value.trim();
  const params = new URLSearchParams();
  if (keyword) params.set("keyword", keyword);
  params.set("limit", String(PAGE_SIZE + 1));
  params.set("offset", String(page * PAGE_SIZE));

  clearPoll();
  setAppError("");
  try {
    const photos = await api(`/api/photos?${params.toString()}`);
    currentPage = page;
    hasNextPage = photos.length > PAGE_SIZE;
    const pagePhotos = photos.slice(0, PAGE_SIZE);
    renderPhotos(pagePhotos);
    renderPagination();
    if (pagePhotos.some((photo) => ["pending", "processing"].includes(photo.processing_status))) {
      pollTimer = setTimeout(() => {
        pollTimer = null;
        loadPhotos(currentPage);
      }, 3000);
    }
  } catch (err) {
    setAppError(err.message);
  }
}

function renderPagination() {
  const pagination = $("pagination");
  const visible = currentPage > 0 || hasNextPage;
  pagination.classList.toggle("hidden", !visible);
  $("page-info").textContent = `第 ${currentPage + 1} 页`;
  $("prev-page").disabled = currentPage === 0;
  $("next-page").disabled = !hasNextPage;
}

function renderPhotos(photos) {
  const grid = $("photo-grid");
  grid.innerHTML = "";
  if (photos.length === 0) {
    grid.innerHTML = '<p class="empty">还没有照片，上传第一张吧 💕</p>';
    return;
  }
  for (const photo of photos) {
    const card = document.createElement("figure");
    card.className = "photo-card";

    const status = photo.processing_status;
    if (status === "pending" || status === "processing") {
      const placeholder = document.createElement("div");
      placeholder.className = "photo-placeholder";
      placeholder.textContent = "图片转换中…";
      card.appendChild(placeholder);
    } else if (status === "failed") {
      const placeholder = document.createElement("div");
      placeholder.className = "photo-placeholder failed";
      placeholder.textContent = "转换失败";
      card.appendChild(placeholder);
    } else {
      const img = document.createElement("img");
      img.src = photo.webp_key
        ? `/api/photos/${photo.id}/content?variant=webp`
        : `/api/photos/${photo.id}/content`;
      img.alt = photo.caption || photo.filename;
      img.loading = "lazy";
      card.appendChild(img);
    }

    const caption = document.createElement("figcaption");
    caption.textContent = [photo.location, photo.caption].filter(Boolean).join(" · ");
    card.appendChild(caption);
    grid.appendChild(card);
  }
}

function splitUploadBatches(files) {
  const batches = [];
  let current = [];
  let currentBytes = 0;
  for (const file of files) {
    const exceedsBytes = current.length > 0 && currentBytes + file.size > MAX_BATCH_BYTES;
    const exceedsCount = current.length >= MAX_BATCH_FILES;
    if (exceedsBytes || exceedsCount) {
      batches.push(current);
      current = [];
      currentBytes = 0;
    }
    current.push(file);
    currentBytes += file.size;
  }
  if (current.length) batches.push(current);
  return batches;
}

function validateSelectedFiles(files) {
  const valid = [];
  const errors = [];
  for (const file of files) {
    const ext = file.name.includes(".") ? file.name.split(".").pop().toLowerCase() : "";
    if (!ALLOWED_EXTENSIONS.has(ext)) {
      errors.push(`${file.name}: 不支持的格式`);
      continue;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      errors.push(`${file.name}: 超过 50MB 限制`);
      continue;
    }
    valid.push(file);
  }
  return { valid, errors };
}

async function upload() {
  const fileInput = $("file");
  const files = Array.from(fileInput.files);
  if (!files.length) return;

  setAppError("");
  const { valid, errors } = validateSelectedFiles(files);
  if (!valid.length) {
    setAppError(errors.join("；"));
    return;
  }

  const batches = splitUploadBatches(valid);
  let uploadedCount = 0;
  try {
    for (let i = 0; i < batches.length; i++) {
      setUploadStatus(`上传中（${i + 1}/${batches.length} 批）...`);
      const form = new FormData();
      for (const file of batches[i]) form.append("files", file);
      form.append("location", $("location").value);
      form.append("tags", $("tags").value);
      form.append("caption", $("caption").value);
      const result = await api("/api/photos/batch", { method: "POST", body: form });
      uploadedCount += result.photos.length;
      for (const item of result.errors) {
        errors.push(`${item.filename}: ${item.message}`);
      }
    }
    setUploadStatus("");
    if (errors.length) setAppError(errors.join("；"));
    if (uploadedCount > 0) {
      hideUploadForm();
      await loadPhotos(0);
    }
  } catch (err) {
    setUploadStatus("");
    setAppError(err.message);
  }
}

function hideUploadForm() {
  $("upload-form").classList.add("hidden");
  $("file").value = "";
  $("location").value = "";
  $("tags").value = "";
  $("caption").value = "";
  setUploadStatus("");
}

$("login-btn").addEventListener("click", login);
$("password").addEventListener("keydown", (e) => {
  if (e.key === "Enter") login();
});
$("logout-btn").addEventListener("click", logout);
$("search-btn").addEventListener("click", search);
$("search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") search();
});
$("upload-btn").addEventListener("click", () => $("upload-form").classList.remove("hidden"));
$("cancel-upload").addEventListener("click", hideUploadForm);
$("submit-upload").addEventListener("click", upload);
$("prev-page").addEventListener("click", () => loadPhotos(currentPage - 1));
$("next-page").addEventListener("click", () => loadPhotos(currentPage + 1));

async function checkSession() {
  try {
    await api("/api/session");
    showApp();
  } catch {
    showLogin();
  }
}

checkSession();
