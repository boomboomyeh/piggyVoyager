const $ = (id) => document.getElementById(id);
const PAGE_SIZE = 100;

let currentPage = 0;
let hasNextPage = false;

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

function showLogin() {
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

  setAppError("");
  try {
    const photos = await api(`/api/photos?${params.toString()}`);
    currentPage = page;
    hasNextPage = photos.length > PAGE_SIZE;
    renderPhotos(photos.slice(0, PAGE_SIZE));
    renderPagination();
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

    const img = document.createElement("img");
    img.src = `/api/photos/${photo.id}/content`;
    img.alt = photo.caption || photo.filename;
    img.loading = "lazy";

    const caption = document.createElement("figcaption");
    caption.textContent = [photo.location, photo.caption].filter(Boolean).join(" · ");

    card.append(img, caption);
    grid.appendChild(card);
  }
}

async function upload() {
  const fileInput = $("file");
  if (!fileInput.files.length) return;

  setAppError("");
  const form = new FormData();
  form.append("file", fileInput.files[0]);
  form.append("location", $("location").value);
  form.append("tags", $("tags").value);
  form.append("caption", $("caption").value);
  try {
    await api("/api/photos", { method: "POST", body: form });
    hideUploadForm();
    await loadPhotos(0);
  } catch (err) {
    setAppError(err.message);
  }
}

function hideUploadForm() {
  $("upload-form").classList.add("hidden");
  $("file").value = "";
  $("location").value = "";
  $("tags").value = "";
  $("caption").value = "";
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
