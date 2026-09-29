const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const res = await fetch(path, options);
  if (res.status === 401) {
    showLogin();
    throw new Error("unauthorized");
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error((body && body.error && body.error.message) || "请求失败");
  }
  return body.data;
}

function showLogin() {
  $("login-view").classList.remove("hidden");
  $("app-view").classList.add("hidden");
}

function showApp() {
  $("login-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  loadPhotos();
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
  await api("/api/logout", { method: "POST" });
  showLogin();
}

async function loadPhotos() {
  const keyword = $("search-input").value.trim();
  const query = keyword ? `?keyword=${encodeURIComponent(keyword)}` : "";
  const photos = await api(`/api/photos${query}`);
  renderPhotos(photos);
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
  const form = new FormData();
  form.append("file", fileInput.files[0]);
  form.append("location", $("location").value);
  form.append("tags", $("tags").value);
  form.append("caption", $("caption").value);
  await api("/api/photos", { method: "POST", body: form });
  hideUploadForm();
  loadPhotos();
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
$("search-btn").addEventListener("click", loadPhotos);
$("search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") loadPhotos();
});
$("upload-btn").addEventListener("click", () => $("upload-form").classList.remove("hidden"));
$("cancel-upload").addEventListener("click", hideUploadForm);
$("submit-upload").addEventListener("click", upload);

async function checkSession() {
  try {
    await api("/api/session");
    showApp();
  } catch {
    showLogin();
  }
}

checkSession();
