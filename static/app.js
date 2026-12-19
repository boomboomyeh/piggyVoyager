const $ = (id) => document.getElementById(id);
const PAGE_SIZE = 100;
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_BATCH_BYTES = 80 * 1024 * 1024;
const MAX_BATCH_FILES = 20;
const ALLOWED_EXTENSIONS = new Set(["jpg", "jpeg", "png", "webp", "cr2", "heic", "heif"]);
const MAPS_SCRIPT_TIMEOUT_MS = 10000;
const DEFAULT_MAP_CENTER = { lat: 20, lng: 0 };
const DEFAULT_MAP_ZOOM = 2;

let currentPage = 0;
let hasNextPage = false;
let pollTimer = null;
let currentPhotos = [];
let places = [];
let activePlace = null;
let organizeMode = false;
let lightboxPhoto = null;
let lightboxPhotos = [];
let lightboxIndex = -1;
let lightboxReturnFocus = null;
let lightboxTouchStart = null;
let downloadBusy = false;
let downloadModalReturnFocus = null;
let uploadBusy = false;
let toastTimer = null;
let mapsConfigPromise = null;
let mapsLoadPromise = null;
const selectedIds = new Set();
const locationEditor = {
  ids: [],
  geo: null,
  source: "manual",
  map: null,
  marker: null,
  saving: false,
  session: 0,
  reverseToken: 0,
  searchToken: 0,
};

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const message = (body && body.error && body.error.message) || "请求失败";
    if (res.status === 401 && !path.startsWith("/api/login")) {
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
  const status = $("upload-status");
  status.textContent = message;
  status.classList.toggle("hidden", !message);
}

function setUploadError(message) {
  const error = $("upload-error");
  error.textContent = message;
  error.classList.toggle("hidden", !message);
}

function showToast(message, kind = "success") {
  const toast = $("toast");
  toast.textContent = message;
  toast.className = kind === "error" ? "toast toast-error" : "toast";
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toast.classList.add("hidden");
    toastTimer = null;
  }, 3200);
}

function formatFileSize(bytes) {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  if (bytes >= 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${bytes} B`;
}

function ensureRuntimeConfig() {
  if (!mapsConfigPromise) {
    mapsConfigPromise = api("/api/config")
      .then((data) => (data && data.google_maps_api_key) || null)
      .catch(() => null);
  }
  return mapsConfigPromise;
}

function clearPoll() {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
}

function showLogin() {
  clearPoll();
  closeLightbox();
  closeLocationModal();
  closeDownloadModal(true);
  hideUploadForm();
  $("toast").classList.add("hidden");
  if (toastTimer) {
    clearTimeout(toastTimer);
    toastTimer = null;
  }
  document.body.classList.remove("has-selection-bar");
  organizeMode = false;
  $("app-view").classList.remove("organize-mode");
  $("organize-toggle").textContent = "整理照片";
  $("organize-toggle").setAttribute("aria-pressed", "false");
  mapsConfigPromise = null;
  selectedIds.clear();
  currentPhotos = [];
  places = [];
  activePlace = null;
  showPasswordStep();
  $("login-view").classList.remove("hidden");
  $("app-view").classList.add("hidden");
}

function showPasswordStep() {
  $("totp-step").classList.add("hidden");
  $("password-step").classList.remove("hidden");
  $("totp-code").value = "";
  $("login-error").textContent = "";
}

function showTotpStep() {
  $("password-step").classList.add("hidden");
  $("totp-step").classList.remove("hidden");
  $("totp-code").value = "";
  $("login-error").textContent = "";
  $("totp-code").focus();
}

function showApp() {
  $("login-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  activePlace = null;
  ensureRuntimeConfig();
  loadPlaces();
  loadPhotos(0);
}

async function login() {
  try {
    const data = await api("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: $("password").value }),
    });
    $("password").value = "";
    $("login-error").textContent = "";
    if (data && data.requires_totp) {
      showTotpStep();
      return;
    }
    showApp();
  } catch (err) {
    $("login-error").textContent = err.message;
  }
}

async function verifyTotp() {
  const code = $("totp-code").value.trim();
  if (!/^\d{6}$/.test(code)) {
    $("login-error").textContent = "请输入 6 位数字验证码";
    return;
  }
  $("login-error").textContent = "";
  try {
    await api("/api/login/totp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code }),
    });
    $("totp-code").value = "";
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
  activePlace = null;
  renderPlaceSelection();
  loadPhotos(0);
}

function placeKey(place) {
  return place.location === null ? "__unplaced__" : place.location;
}

function isActivePlace(place) {
  return activePlace !== null && placeKey(activePlace) === placeKey(place);
}

function formatPhotoDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return `${date.getFullYear()}.${String(date.getMonth() + 1).padStart(2, "0")}.${String(
    date.getDate(),
  ).padStart(2, "0")}`;
}

function formatPlaceDates(place) {
  const formatMonth = (iso) => {
    const date = new Date(iso);
    return `${date.getFullYear()}.${String(date.getMonth() + 1).padStart(2, "0")}`;
  };
  const start = place.start_at ? formatMonth(place.start_at) : "";
  const end = place.end_at ? formatMonth(place.end_at) : "";
  if (start && end && start !== end) return `${start} – ${end}`;
  return start || end;
}

function renderPlaceSelection() {
  $("show-all-photos").classList.toggle("hidden", activePlace === null);
  $("photos-title").textContent = activePlace
    ? activePlace.location || "未标记地点"
    : "全部照片";
  renderPlaces();
}

function renderPlaces() {
  const grid = $("places-grid");
  grid.innerHTML = "";
  const empty = places.length === 0;
  grid.classList.toggle("hidden", empty);
  $("places-empty").classList.toggle("hidden", !empty);
  for (const place of places) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "place-card";
    if (isActivePlace(place)) card.classList.add("active");

    const cover = document.createElement("div");
    cover.className = "place-cover";
    if (place.cover_thumb_url) {
      const img = document.createElement("img");
      img.src = place.cover_thumb_url;
      img.alt = place.location || "未标记地点";
      img.loading = "lazy";
      cover.appendChild(img);
    } else {
      cover.textContent = "暂无封面";
    }

    const info = document.createElement("div");
    info.className = "place-info";
    const name = document.createElement("span");
    name.className = "place-name";
    name.textContent = place.location || "未标记地点";
    const meta = document.createElement("span");
    meta.className = "place-meta";
    const dates = formatPlaceDates(place);
    meta.textContent = [place.photo_count + " 张", dates].filter(Boolean).join(" · ");
    info.append(name, meta);
    card.append(cover, info);
    card.addEventListener("click", () => {
      activePlace = isActivePlace(place) ? null : place;
      $("search-input").value = "";
      renderPlaceSelection();
      loadPhotos(0);
    });
    grid.appendChild(card);
  }
}

async function loadPlaces() {
  try {
    const data = await api("/api/places");
    places = (data && data.places) || [];
    renderPlaceSelection();
  } catch (err) {
    setAppError(err.message);
  }
}

async function loadPhotos(page = 0, preserveSelection = false) {
  const keyword = $("search-input").value.trim();
  const params = new URLSearchParams();
  if (keyword) params.set("keyword", keyword);
  if (activePlace) {
    if (activePlace.location === null) params.set("unplaced", "true");
    else params.set("location", activePlace.location);
  }
  params.set("limit", String(PAGE_SIZE + 1));
  params.set("offset", String(page * PAGE_SIZE));

  clearPoll();
  if (!preserveSelection) selectedIds.clear();
  setAppError("");
  try {
    const photos = await api(`/api/photos?${params.toString()}`);
    currentPage = page;
    hasNextPage = photos.length > PAGE_SIZE;
    const pagePhotos = photos.slice(0, PAGE_SIZE);
    currentPhotos = pagePhotos;
    for (const id of Array.from(selectedIds)) {
      if (!pagePhotos.some((photo) => photo.id === id)) selectedIds.delete(id);
    }
    renderPhotos(pagePhotos);
    renderPagination();
    updateSelectionBar();
    if (pagePhotos.some((photo) => ["pending", "processing"].includes(photo.processing_status))) {
      pollTimer = setTimeout(() => {
        pollTimer = null;
        loadPlaces();
        loadPhotos(currentPage, true);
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
    grid.innerHTML = '<p class="empty">还没有照片，记录第一段旅行回忆吧 💕</p>';
    return;
  }
  for (const photo of photos) {
    const card = document.createElement("figure");
    card.className = "photo-card";

    const actions = document.createElement("div");
    actions.className = "card-actions";
    actions.addEventListener("click", (event) => event.stopPropagation());
    const selectHit = document.createElement("label");
    selectHit.className = "photo-select-hit";
    selectHit.title = "选择照片";
    const select = document.createElement("input");
    select.type = "checkbox";
    select.className = "photo-select";
    select.setAttribute("aria-label", `选择 ${photo.filename}`);
    select.checked = selectedIds.has(photo.id);
    select.addEventListener("change", () => {
      if (select.checked) selectedIds.add(photo.id);
      else selectedIds.delete(photo.id);
      updateSelectionBar();
    });
    selectHit.appendChild(select);
    const deleteButton = document.createElement("button");
    deleteButton.className = "delete-single";
    deleteButton.textContent = "删除";
    deleteButton.setAttribute("aria-label", `删除 ${photo.filename}`);
    deleteButton.addEventListener("click", () => deletePhoto(photo));
    const editButton = document.createElement("button");
    editButton.className = "edit-single";
    editButton.textContent = "改地点";
    editButton.setAttribute("aria-label", `编辑 ${photo.filename} 的地点`);
    editButton.addEventListener("click", () => openLocationEditor([photo]));
    const cardButtons = document.createElement("div");
    cardButtons.className = "card-buttons";
    cardButtons.append(editButton, deleteButton);
    actions.append(selectHit, cardButtons);
    card.appendChild(actions);

    const status = photo.processing_status;
    let media = null;
    if (status === "pending" || status === "processing") {
      media = createPlaceholder("图片转换中…");
    } else if (status === "failed") {
      media = createPlaceholder("转换失败");
      media.classList.add("failed");
    } else if (photo.thumb_url) {
      const img = document.createElement("img");
      img.src = photo.thumb_url;
      img.alt = photo.caption || photo.location || photo.filename;
      img.loading = "lazy";
      img.addEventListener("error", () => {
        img.replaceWith(createPlaceholder("预览加载失败"));
      });
      if (photo.display_url) {
        const openButton = document.createElement("button");
        openButton.type = "button";
        openButton.className = "photo-open";
        openButton.setAttribute(
          "aria-label",
          `查看 ${photo.location || photo.caption || photo.filename}`,
        );
        openButton.appendChild(img);
        openButton.addEventListener("click", () => openLightbox(photo));
        media = openButton;
      } else {
        media = img;
      }
    } else {
      media = createPlaceholder("暂无 WebP 预览");
    }
    if (media) card.appendChild(media);

    const caption = document.createElement("figcaption");
    caption.className = "photo-caption";
    const title = document.createElement("span");
    title.className = "photo-title";
    title.textContent = photo.location || photo.caption || photo.filename;
    caption.appendChild(title);
    if (photo.location && photo.caption) {
      const note = document.createElement("span");
      note.className = "photo-note";
      note.textContent = photo.caption;
      caption.appendChild(note);
    }
    const date = formatPhotoDate(photo.taken_at);
    if (date) {
      const meta = document.createElement("span");
      meta.className = "photo-meta";
      meta.textContent = date;
      caption.appendChild(meta);
    }
    card.appendChild(caption);
    grid.appendChild(card);
  }
}

function createPlaceholder(text) {
  const placeholder = document.createElement("div");
  placeholder.className = "photo-placeholder";
  placeholder.textContent = text;
  return placeholder;
}

function openLightbox(photo) {
  if (!photo.display_url) return;
  lightboxPhotos = currentPhotos.filter((item) => item.display_url);
  lightboxIndex = lightboxPhotos.findIndex((item) => item.id === photo.id);
  if (lightboxIndex < 0) {
    lightboxPhotos = [photo];
    lightboxIndex = 0;
  }
  lightboxReturnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  renderLightboxPhoto();
  $("lightbox").classList.remove("hidden");
  document.body.classList.add("lightbox-open");
  $("lightbox-close").focus();
}

function renderLightboxPhoto() {
  const photo = lightboxPhotos[lightboxIndex];
  if (!photo) return;
  lightboxPhoto = photo;
  const image = $("lightbox-image");
  image.src = photo.display_url || "";
  image.alt = photo.caption || photo.location || photo.filename;
  $("lightbox-title").textContent = photo.location || photo.caption || photo.filename;
  const details = [];
  const date = formatPhotoDate(photo.taken_at);
  if (date) details.push(date);
  if (photo.location && photo.caption) details.push(photo.caption);
  if (!details.length) details.push(photo.filename);
  $("lightbox-caption").textContent = details.join(" · ");
  const multiple = lightboxPhotos.length > 1;
  $("lightbox-counter").textContent = multiple ? `${lightboxIndex + 1} / ${lightboxPhotos.length}` : "";
  $("lightbox-prev").classList.toggle("hidden", !multiple);
  $("lightbox-next").classList.toggle("hidden", !multiple);
}

function stepLightbox(delta) {
  if (lightboxPhotos.length < 2) return;
  lightboxIndex = (lightboxIndex + delta + lightboxPhotos.length) % lightboxPhotos.length;
  renderLightboxPhoto();
}

function closeLightbox() {
  lightboxPhoto = null;
  lightboxPhotos = [];
  lightboxIndex = -1;
  lightboxTouchStart = null;
  $("lightbox").classList.add("hidden");
  document.body.classList.remove("lightbox-open");
  $("lightbox-image").src = "";
  const focusTarget = lightboxReturnFocus;
  lightboxReturnFocus = null;
  if (focusTarget && focusTarget.isConnected) focusTarget.focus();
}

function trapLightboxFocus(event) {
  const buttons = Array.from($("lightbox").querySelectorAll("button")).filter(
    (button) => !button.classList.contains("hidden") && !button.disabled,
  );
  if (!buttons.length) return;
  const first = buttons[0];
  const last = buttons[buttons.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

function updateSelectionBar() {
  const canOrganize = currentPhotos.length > 0;
  $("organize-toggle").classList.toggle("hidden", !canOrganize);
  if (!canOrganize && organizeMode) {
    organizeMode = false;
    $("app-view").classList.remove("organize-mode");
    $("organize-toggle").textContent = "整理照片";
    $("organize-toggle").setAttribute("aria-pressed", "false");
    selectedIds.clear();
  }
  const visible = organizeMode && canOrganize;
  $("selection-bar").classList.toggle("hidden", !visible);
  document.body.classList.toggle("has-selection-bar", visible);
  const count = selectedIds.size;
  $("selected-count").textContent = `已选 ${count} 张`;
  $("edit-location-selected").disabled = count === 0;
  $("delete-selected").disabled = count === 0;
  $("download-selected").disabled = count === 0;
  const selectAll = $("select-all");
  const selectedOnPage = currentPhotos.filter((photo) => selectedIds.has(photo.id)).length;
  selectAll.checked = currentPhotos.length > 0 && selectedOnPage === currentPhotos.length;
  selectAll.indeterminate = selectedOnPage > 0 && selectedOnPage < currentPhotos.length;
}

function setOrganizeMode(active) {
  organizeMode = active && currentPhotos.length > 0;
  $("app-view").classList.toggle("organize-mode", organizeMode);
  $("organize-toggle").textContent = organizeMode ? "完成整理" : "整理照片";
  $("organize-toggle").setAttribute("aria-pressed", String(organizeMode));
  if (!organizeMode) {
    selectedIds.clear();
    document.querySelectorAll(".photo-select").forEach((checkbox) => {
      checkbox.checked = false;
    });
  }
  updateSelectionBar();
}

function toggleSelectAll() {
  const checked = $("select-all").checked;
  for (const photo of currentPhotos) {
    if (checked) selectedIds.add(photo.id);
    else selectedIds.delete(photo.id);
  }
  document.querySelectorAll(".photo-select").forEach((checkbox) => {
    checkbox.checked = checked;
  });
  updateSelectionBar();
}

async function reloadAfterDelete() {
  const targetPage = currentPage > 0 && currentPhotos.length <= 1 ? currentPage - 1 : currentPage;
  await Promise.all([loadPhotos(targetPage), loadPlaces()]);
}

async function deletePhoto(photo) {
  if (!confirm(`确定删除「${photo.filename}」吗？删除后无法恢复`)) return;
  setAppError("");
  try {
    await api(`/api/photos/${photo.id}`, { method: "DELETE" });
    selectedIds.delete(photo.id);
    showToast("照片已删除");
    await reloadAfterDelete();
  } catch (err) {
    setAppError(err.message);
  }
}

async function deleteSelected() {
  const ids = Array.from(selectedIds);
  if (!ids.length) return;
  if (!confirm(`确定删除所选 ${ids.length} 张照片吗？删除后无法恢复`)) return;
  setAppError("");
  try {
    await api("/api/photos/batch-delete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids }),
    });
    selectedIds.clear();
    showToast(`已删除 ${ids.length} 张照片`);
    await reloadAfterDelete();
  } catch (err) {
    setAppError(err.message);
  }
}

function selectedDownloadFormats() {
  const formats = [];
  if ($("format-original").checked) formats.push("original");
  if ($("format-webp").checked) formats.push("webp");
  if ($("format-jpeg").checked) formats.push("jpeg");
  return formats;
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function openDownloadModal() {
  if (!selectedIds.size) return;
  downloadModalReturnFocus =
    document.activeElement instanceof HTMLElement ? document.activeElement : null;
  $("download-summary").textContent = `已选择 ${selectedIds.size} 张照片，将打包为一个 ZIP 文件下载。`;
  $("download-error").textContent = "";
  $("download-status").classList.add("hidden");
  $("download-status").textContent = "";
  $("download-modal").classList.remove("hidden");
  document.body.classList.add("modal-open");
  const checked = $("download-modal").querySelector(".format-option input:checked");
  (checked || $("format-original")).focus();
}

function closeDownloadModal(force = false) {
  if (downloadBusy && !force) return;
  if (force) downloadBusy = false;
  $("download-modal").classList.add("hidden");
  document.body.classList.remove("modal-open");
  $("download-error").textContent = "";
  $("download-status").classList.add("hidden");
  $("download-status").textContent = "";
  const focusTarget = downloadModalReturnFocus;
  downloadModalReturnFocus = null;
  if (focusTarget && focusTarget.isConnected && !focusTarget.disabled) focusTarget.focus();
}

function resetDownloadControls() {
  $("download-confirm-btn").disabled = false;
  $("download-confirm-btn").textContent = "下载 ZIP";
  $("download-cancel-btn").disabled = false;
  $("download-modal-close").disabled = false;
}

async function downloadSelected() {
  if (downloadBusy) return;
  const ids = Array.from(selectedIds);
  if (!ids.length) {
    closeDownloadModal();
    return;
  }
  const formats = selectedDownloadFormats();
  if (!formats.length) {
    $("download-error").textContent = "请至少选择一种下载格式";
    return;
  }
  downloadBusy = true;
  $("download-error").textContent = "";
  $("download-status").textContent = "正在准备 ZIP…";
  $("download-status").classList.remove("hidden");
  $("download-confirm-btn").disabled = true;
  $("download-confirm-btn").textContent = "正在准备…";
  $("download-cancel-btn").disabled = true;
  $("download-modal-close").disabled = true;
  let completed = false;
  try {
    const data = await api("/api/photos/download-links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, formats }),
    });
    const files = data.files || [];
    if (!files.length) throw new Error("没有可下载的照片");
    const zipEntries = [];
    for (let index = 0; index < files.length; index += 1) {
      const file = files[index];
      $("download-status").textContent = `正在准备 ZIP（${index + 1} / ${files.length}）…`;
      const res = await fetch(file.url);
      if (!res.ok) throw new Error(`下载失败：${file.filename}`);
      const buffer = await res.arrayBuffer();
      zipEntries.push({ name: file.filename, data: new Uint8Array(buffer) });
    }
    triggerBlobDownload(createZipBlob(zipEntries), "piggyvoyager-photos.zip");
    showToast("ZIP 已开始下载");
    completed = true;
  } catch (err) {
    $("download-error").textContent = err.message;
  } finally {
    downloadBusy = false;
    resetDownloadControls();
    if (completed) {
      closeDownloadModal();
    } else {
      $("download-status").classList.add("hidden");
      $("download-status").textContent = "";
    }
  }
}

function sameGeo(left, right) {
  if (!left && !right) return true;
  if (!left || !right) return false;
  return left.latitude === right.latitude && left.longitude === right.longitude;
}

function formatCoord(value) {
  return String(Number(value.toFixed(6)));
}

function loadGoogleMaps(apiKey) {
  if (window.google && window.google.maps) return Promise.resolve(window.google.maps);
  if (!apiKey) return Promise.reject(new Error("未配置地图 Key"));
  if (mapsLoadPromise) return mapsLoadPromise;
  mapsLoadPromise = new Promise((resolve, reject) => {
    const callbackName = "__piggyVoyagerMapsReady";
    let settled = false;
    let timer = null;
    const finish = (error) => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      delete window[callbackName];
      if (error) reject(error);
      else resolve(window.google.maps);
    };
    timer = setTimeout(() => finish(new Error("地图加载超时")), MAPS_SCRIPT_TIMEOUT_MS);
    window[callbackName] = () => finish(null);
    const script = document.createElement("script");
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(apiKey)}&language=zh-CN&loading=async&callback=${callbackName}`;
    script.async = true;
    script.defer = true;
    script.onerror = () => finish(new Error("地图加载失败"));
    document.head.appendChild(script);
  });
  return mapsLoadPromise;
}

function setLocationMapState(state) {
  const wrap = $("location-map-wrap");
  wrap.classList.remove("map-ready", "map-unavailable");
  if (state === "ready") {
    wrap.classList.add("map-ready");
    return;
  }
  if (state === "unavailable") {
    wrap.classList.add("map-unavailable");
    $("location-map-status").textContent = "地图暂不可用，请手动输入地点和经纬度";
    return;
  }
  $("location-map-status").textContent = "地图加载中...";
}

function syncLocationMap() {
  const map = locationEditor.map;
  const marker = locationEditor.marker;
  if (!map || !marker) return;
  if (window.google && window.google.maps && window.google.maps.event) {
    window.google.maps.event.trigger(map, "resize");
  }
  if (!locationEditor.geo) {
    marker.setVisible(false);
    map.setCenter(DEFAULT_MAP_CENTER);
    map.setZoom(DEFAULT_MAP_ZOOM);
    return;
  }
  const position = {
    lat: locationEditor.geo.latitude,
    lng: locationEditor.geo.longitude,
  };
  marker.setPosition(position);
  marker.setVisible(true);
  map.setCenter(position);
  map.setZoom(15);
}

async function setupLocationEditorMap(session) {
  if (locationEditor.map) {
    setLocationMapState("ready");
    syncLocationMap();
    return;
  }
  setLocationMapState("loading");
  const apiKey = await ensureRuntimeConfig();
  if (session !== locationEditor.session) return;
  let maps;
  try {
    maps = await loadGoogleMaps(apiKey);
  } catch {
    if (session === locationEditor.session) setLocationMapState("unavailable");
    return;
  }
  if (session !== locationEditor.session) return;
  const center = locationEditor.geo
    ? { lat: locationEditor.geo.latitude, lng: locationEditor.geo.longitude }
    : DEFAULT_MAP_CENTER;
  const map = new maps.Map($("location-map"), {
    center,
    zoom: locationEditor.geo ? 15 : DEFAULT_MAP_ZOOM,
    mapTypeControl: false,
    streetViewControl: false,
    fullscreenControl: false,
  });
  const marker = new maps.Marker({
    map,
    position: center,
    draggable: true,
    visible: Boolean(locationEditor.geo),
  });
  map.addListener("click", (event) => {
    if (!event.latLng) return;
    applyGeoToEditor(event.latLng.lat(), event.latLng.lng(), {
      source: "map",
      reverse: true,
    });
  });
  marker.addListener("dragend", (event) => {
    if (!event.latLng) return;
    applyGeoToEditor(event.latLng.lat(), event.latLng.lng(), {
      source: "map",
      reverse: true,
    });
  });
  locationEditor.map = map;
  locationEditor.marker = marker;
  setLocationMapState("ready");
  syncLocationMap();
}

function applyGeoToEditor(latitude, longitude, options = {}) {
  const { source = "manual", moveMap = false, reverse = false } = options;
  locationEditor.geo = { latitude, longitude };
  locationEditor.source = source;
  $("location-edit-lat").value = formatCoord(latitude);
  $("location-edit-lng").value = formatCoord(longitude);
  const marker = locationEditor.marker;
  if (marker) {
    const position = { lat: latitude, lng: longitude };
    marker.setPosition(position);
    marker.setVisible(true);
    if (moveMap && locationEditor.map) {
      locationEditor.map.setCenter(position);
      locationEditor.map.setZoom(15);
    }
  }
  $("location-modal-error").textContent = "";
  if (reverse) reverseGeocodeIntoEditor(latitude, longitude);
}

async function reverseGeocodeIntoEditor(latitude, longitude) {
  const token = ++locationEditor.reverseToken;
  try {
    const data = await api("/api/geo/reverse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ latitude, longitude }),
    });
    if (token !== locationEditor.reverseToken || $("location-modal").classList.contains("hidden")) {
      return;
    }
    if (data && data.location) $("location-edit-text").value = data.location;
  } catch {
    if (token !== locationEditor.reverseToken || $("location-modal").classList.contains("hidden")) {
      return;
    }
    $("location-modal-error").textContent = "地址解析失败，可手动填写地点文本";
  }
}

function handleManualCoordInput() {
  $("location-modal-error").textContent = "";
  locationEditor.source = "manual";
  locationEditor.reverseToken += 1;
  const latText = $("location-edit-lat").value.trim();
  const lngText = $("location-edit-lng").value.trim();
  if (!latText && !lngText) {
    locationEditor.geo = null;
    if (locationEditor.marker) locationEditor.marker.setVisible(false);
    return;
  }
  const latitude = Number(latText);
  const longitude = Number(lngText);
  const valid =
    latText &&
    lngText &&
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    latitude >= -90 &&
    latitude <= 90 &&
    longitude >= -180 &&
    longitude <= 180;
  if (!valid) {
    locationEditor.geo = null;
    if (locationEditor.marker) locationEditor.marker.setVisible(false);
    return;
  }
  locationEditor.geo = { latitude, longitude };
  if (locationEditor.marker) {
    locationEditor.marker.setPosition({ lat: latitude, lng: longitude });
    locationEditor.marker.setVisible(true);
  }
}

function hideSearchResults() {
  locationEditor.searchToken += 1;
  const results = $("location-search-results");
  results.classList.add("hidden");
  results.innerHTML = "";
}

function renderLocationSearchResults(candidates) {
  const results = $("location-search-results");
  results.innerHTML = "";
  if (!candidates.length) {
    const empty = document.createElement("p");
    empty.className = "hint";
    empty.textContent = "未找到匹配地点";
    results.appendChild(empty);
    results.classList.remove("hidden");
    return;
  }
  for (const candidate of candidates) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "search-result";
    button.textContent = candidate.location;
    button.addEventListener("click", () => selectLocationCandidate(candidate));
    results.appendChild(button);
  }
  results.classList.remove("hidden");
}

function selectLocationCandidate(candidate) {
  if (!candidate || !candidate.geo) return;
  $("location-edit-text").value = candidate.location || "";
  applyGeoToEditor(candidate.geo.latitude, candidate.geo.longitude, {
    source: "map",
    moveMap: true,
  });
  hideSearchResults();
}

async function performLocationSearch() {
  const query = $("location-search-input").value.trim();
  if (!query) return;
  const token = ++locationEditor.searchToken;
  const results = $("location-search-results");
  results.innerHTML = "";
  results.classList.remove("hidden");
  results.textContent = "搜索中...";
  $("location-modal-error").textContent = "";
  try {
    const data = await api("/api/geo/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    if (token !== locationEditor.searchToken || $("location-modal").classList.contains("hidden")) {
      return;
    }
    renderLocationSearchResults((data && data.candidates) || []);
  } catch (err) {
    if (token !== locationEditor.searchToken) return;
    results.classList.add("hidden");
    results.innerHTML = "";
    $("location-modal-error").textContent = err.message;
  }
}

function openLocationEditor(photos) {
  if (!photos.length) return;
  const first = photos[0];
  const allSameLocation = photos.every(
    (photo) => (photo.location || "") === (first.location || ""),
  );
  const allSameGeo = photos.every((photo) => sameGeo(photo.geo, first.geo));
  const initialGeo =
    allSameGeo && first.geo
      ? { latitude: first.geo.latitude, longitude: first.geo.longitude }
      : null;

  locationEditor.ids = photos.map((photo) => photo.id);
  locationEditor.geo = initialGeo;
  locationEditor.source = "manual";
  locationEditor.saving = false;
  locationEditor.reverseToken += 1;
  locationEditor.searchToken += 1;

  $("location-edit-text").value = allSameLocation ? first.location || "" : "";
  $("location-edit-lat").value = initialGeo ? formatCoord(initialGeo.latitude) : "";
  $("location-edit-lng").value = initialGeo ? formatCoord(initialGeo.longitude) : "";
  $("location-search-input").value = "";
  $("location-search-results").classList.add("hidden");
  $("location-search-results").innerHTML = "";
  $("location-modal-title").textContent =
    photos.length === 1 ? "编辑地点" : `编辑地点（${photos.length} 张）`;
  const mismatch = photos.length > 1 && (!allSameLocation || !allSameGeo);
  $("location-modal-hint").textContent = mismatch
    ? "所选照片的地点不完全一致，保存后将统一覆盖。"
    : "";
  $("location-modal-error").textContent = "";
  $("location-save-btn").disabled = false;
  $("location-modal").classList.remove("hidden");
  document.body.classList.add("modal-open");

  const session = ++locationEditor.session;
  setupLocationEditorMap(session);
}

function closeLocationModal() {
  $("location-modal").classList.add("hidden");
  locationEditor.session += 1;
  locationEditor.reverseToken += 1;
  locationEditor.searchToken += 1;
  locationEditor.ids = [];
  locationEditor.saving = false;
  $("location-save-btn").disabled = false;
  $("location-modal-error").textContent = "";
  $("location-search-results").classList.add("hidden");
  $("location-search-results").innerHTML = "";
  document.body.classList.remove("modal-open");
}

function clearLocationEditor() {
  locationEditor.geo = null;
  locationEditor.source = "manual";
  locationEditor.reverseToken += 1;
  hideSearchResults();
  $("location-edit-text").value = "";
  $("location-edit-lat").value = "";
  $("location-edit-lng").value = "";
  $("location-search-input").value = "";
  $("location-modal-error").textContent = "";
  if (locationEditor.marker) locationEditor.marker.setVisible(false);
  if (locationEditor.map) {
    locationEditor.map.setCenter(DEFAULT_MAP_CENTER);
    locationEditor.map.setZoom(DEFAULT_MAP_ZOOM);
  }
}

async function saveLocationEditor() {
  if (locationEditor.saving) return;
  $("location-modal-error").textContent = "";
  const locationText = $("location-edit-text").value.trim();
  const latText = $("location-edit-lat").value.trim();
  const lngText = $("location-edit-lng").value.trim();

  let geo = null;
  if (latText || lngText) {
    if (!latText || !lngText) {
      $("location-modal-error").textContent = "请同时填写纬度和经度";
      return;
    }
    const latitude = Number(latText);
    const longitude = Number(lngText);
    const valid =
      Number.isFinite(latitude) &&
      Number.isFinite(longitude) &&
      latitude >= -90 &&
      latitude <= 90 &&
      longitude >= -180 &&
      longitude <= 180;
    if (!valid) {
      $("location-modal-error").textContent = "经纬度超出范围";
      return;
    }
    geo = { latitude, longitude };
  }

  const hasLocation = locationText.length > 0;
  const source = hasLocation || geo ? (locationEditor.source === "map" ? "map" : "manual") : null;
  const payload = {
    location: hasLocation ? locationText : null,
    geo,
    source,
  };
  locationEditor.saving = true;
  $("location-save-btn").disabled = true;
  try {
    if (locationEditor.ids.length === 1) {
      await api(`/api/photos/${locationEditor.ids[0]}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } else {
      await api("/api/photos/batch-location", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ids: locationEditor.ids, ...payload }),
      });
    }
    showToast("地点已更新");
    closeLightbox();
    closeLocationModal();
    await Promise.all([loadPhotos(currentPage, true), loadPlaces()]);
  } catch (err) {
    $("location-modal-error").textContent = err.message;
    locationEditor.saving = false;
    $("location-save-btn").disabled = false;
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

async function uploadBatch(files, batchIndex, batchCount, tags, caption) {
  const errors = [];
  const presign = await api("/api/photos/presign", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      files: files.map((file, index) => ({
        index,
        filename: file.name,
        size: file.size,
      })),
    }),
  });
  for (const item of presign.errors) {
    errors.push(`${item.filename}: ${item.message}`);
  }

  setUploadStatus(`正在上传第 ${batchIndex} / ${batchCount} 批…`);
  const uploadResults = await Promise.all(
    presign.items.map(async (item) => {
      const file = files[item.index];
      if (!file) return { error: `上传文件缺失` };
      try {
        const res = await fetch(item.upload_url, {
          method: "PUT",
          headers: item.headers,
          body: file,
        });
        if (!res.ok) return { error: `${file.name}: 上传失败 (${res.status})` };
        return { item };
      } catch {
        return { error: `${file.name}: 上传失败` };
      }
    }),
  );
  const uploadedItems = [];
  for (const result of uploadResults) {
    if (result.error) errors.push(result.error);
    else uploadedItems.push(result.item);
  }
  if (!uploadedItems.length) return { uploadedCount: 0, errors };

  setUploadStatus(`正在保存第 ${batchIndex} / ${batchCount} 批…`);
  const confirmed = await api("/api/photos/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      items: uploadedItems.map((item) => ({
        photo_id: item.photo_id,
        key: item.key,
        filename: item.filename,
      })),
      tags,
      caption,
    }),
  });
  for (const item of confirmed.errors) {
    errors.push(`${item.filename}: ${item.message}`);
  }
  return { uploadedCount: confirmed.photos.length, errors };
}

function updateUploadSelection() {
  const files = Array.from($("file").files);
  const selection = $("file-selection");
  if (!files.length) {
    selection.textContent = "可一次选择多张照片，自动分批上传。";
    setUploadError("");
    return;
  }
  const { valid, errors } = validateSelectedFiles(files);
  const totalBytes = valid.reduce((sum, file) => sum + file.size, 0);
  const parts = [];
  if (valid.length) parts.push(`已选择 ${valid.length} 张照片（${formatFileSize(totalBytes)}）`);
  if (errors.length) parts.push(`${errors.length} 个文件不符合要求`);
  selection.textContent = parts.join("，");
  setUploadError(errors.join("；"));
}

function setUploadBusy(busy) {
  uploadBusy = busy;
  $("file").disabled = busy;
  $("tags").disabled = busy;
  $("caption").disabled = busy;
  $("submit-upload").disabled = busy;
  $("submit-upload").textContent = busy ? "上传中…" : "开始上传";
  $("cancel-upload").disabled = busy;
}

function openUploadPanel() {
  const panel = $("upload-form");
  panel.classList.remove("hidden");
  setUploadError("");
  updateUploadSelection();
  panel.scrollIntoView({ block: "nearest" });
  $("file").focus();
}

function closeUploadPanel() {
  if (uploadBusy) return;
  hideUploadForm();
  $("upload-btn").focus();
}

function hideUploadForm() {
  $("upload-form").classList.add("hidden");
  $("file").value = "";
  $("tags").value = "";
  $("caption").value = "";
  setUploadBusy(false);
  setUploadError("");
  setUploadStatus("");
  $("file-selection").textContent = "可一次选择多张照片，自动分批上传。";
}

async function upload() {
  if (uploadBusy) return;
  setAppError("");
  setUploadError("");
  const fileInput = $("file");
  const files = Array.from(fileInput.files);
  if (!files.length) {
    setUploadError("请先选择要上传的照片");
    return;
  }
  const { valid, errors } = validateSelectedFiles(files);
  if (!valid.length) {
    setUploadError(errors.join("；"));
    return;
  }
  const batches = splitUploadBatches(valid);
  const tags = $("tags").value;
  const caption = $("caption").value;
  let uploadedCount = 0;
  setUploadBusy(true);
  setUploadStatus(`准备上传 ${valid.length} 张照片…`);
  try {
    for (let i = 0; i < batches.length; i += 1) {
      const result = await uploadBatch(batches[i], i + 1, batches.length, tags, caption);
      uploadedCount += result.uploadedCount;
      errors.push(...result.errors);
    }
    if (uploadedCount > 0) {
      hideUploadForm();
      if (errors.length) setAppError(errors.join("；"));
      const message = errors.length
        ? `已上传 ${uploadedCount} 张，${errors.length} 个文件未成功`
        : `已上传 ${uploadedCount} 张照片`;
      showToast(message, errors.length ? "error" : "success");
      await Promise.all([loadPhotos(0), loadPlaces()]);
    } else {
      setUploadError(errors.join("；") || "上传失败");
    }
  } catch (err) {
    if (uploadedCount > 0) {
      hideUploadForm();
      setAppError(err.message);
      showToast(`已上传 ${uploadedCount} 张，其余上传中断`, "error");
      await Promise.all([loadPhotos(0), loadPlaces()]);
    } else {
      setUploadError(err.message);
    }
  } finally {
    setUploadStatus("");
    setUploadBusy(false);
  }
}

$("login-btn").addEventListener("click", login);
$("password").addEventListener("keydown", (e) => {
  if (e.key === "Enter") login();
});
$("totp-btn").addEventListener("click", verifyTotp);
$("totp-code").addEventListener("keydown", (e) => {
  if (e.key === "Enter") verifyTotp();
});
$("totp-back-btn").addEventListener("click", showPasswordStep);
$("logout-btn").addEventListener("click", logout);
$("search-btn").addEventListener("click", search);
$("search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") search();
});
$("show-all-photos").addEventListener("click", () => {
  activePlace = null;
  $("search-input").value = "";
  renderPlaceSelection();
  loadPhotos(0);
});
$("upload-btn").addEventListener("click", openUploadPanel);
$("file").addEventListener("change", updateUploadSelection);
$("cancel-upload").addEventListener("click", closeUploadPanel);
$("submit-upload").addEventListener("click", upload);
$("prev-page").addEventListener("click", () => loadPhotos(currentPage - 1));
$("next-page").addEventListener("click", () => loadPhotos(currentPage + 1));
$("organize-toggle").addEventListener("click", () => setOrganizeMode(!organizeMode));
$("select-all").addEventListener("change", toggleSelectAll);
$("edit-location-selected").addEventListener("click", () => {
  const photos = currentPhotos.filter((photo) => selectedIds.has(photo.id));
  openLocationEditor(photos);
});
$("delete-selected").addEventListener("click", deleteSelected);
$("download-selected").addEventListener("click", openDownloadModal);
$("download-modal-close").addEventListener("click", () => closeDownloadModal());
$("download-cancel-btn").addEventListener("click", () => closeDownloadModal());
$("download-confirm-btn").addEventListener("click", downloadSelected);
$("download-modal").addEventListener("click", (event) => {
  if (event.target === $("download-modal")) closeDownloadModal();
});
$("lightbox-close").addEventListener("click", closeLightbox);
$("lightbox-prev").addEventListener("click", (event) => {
  event.stopPropagation();
  stepLightbox(-1);
});
$("lightbox-next").addEventListener("click", (event) => {
  event.stopPropagation();
  stepLightbox(1);
});
$("lightbox-edit-location").addEventListener("click", () => {
  if (lightboxPhoto) openLocationEditor([lightboxPhoto]);
});
$("lightbox").addEventListener("click", (event) => {
  if (event.target === $("lightbox")) closeLightbox();
});
$("lightbox").addEventListener(
  "touchstart",
  (event) => {
    if (event.touches.length !== 1) {
      lightboxTouchStart = null;
      return;
    }
    lightboxTouchStart = { x: event.touches[0].clientX, y: event.touches[0].clientY };
  },
  { passive: true },
);
$("lightbox").addEventListener(
  "touchend",
  (event) => {
    if (!lightboxTouchStart || event.changedTouches.length !== 1) return;
    const deltaX = event.changedTouches[0].clientX - lightboxTouchStart.x;
    const deltaY = event.changedTouches[0].clientY - lightboxTouchStart.y;
    lightboxTouchStart = null;
    if (Math.abs(deltaX) < 45 || Math.abs(deltaX) <= Math.abs(deltaY)) return;
    stepLightbox(deltaX < 0 ? 1 : -1);
  },
  { passive: true },
);
$("lightbox").addEventListener("touchcancel", () => {
  lightboxTouchStart = null;
});
$("location-modal-close").addEventListener("click", closeLocationModal);
$("location-cancel-btn").addEventListener("click", closeLocationModal);
$("location-clear-btn").addEventListener("click", clearLocationEditor);
$("location-save-btn").addEventListener("click", saveLocationEditor);
$("location-search-btn").addEventListener("click", performLocationSearch);
$("location-search-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    performLocationSearch();
  }
});
$("location-edit-lat").addEventListener("input", handleManualCoordInput);
$("location-edit-lng").addEventListener("input", handleManualCoordInput);
$("location-modal").addEventListener("click", (event) => {
  if (event.target === $("location-modal")) closeLocationModal();
});
document.addEventListener("keydown", (event) => {
  const downloadModalOpen = !$("download-modal").classList.contains("hidden");
  const locationModalOpen = !$("location-modal").classList.contains("hidden");
  const lightboxOpen = !$("lightbox").classList.contains("hidden");
  if (event.key === "Escape") {
    if (downloadModalOpen) {
      closeDownloadModal();
      return;
    }
    if (locationModalOpen) {
      closeLocationModal();
      return;
    }
    if (lightboxOpen) closeLightbox();
    return;
  }
  if (!lightboxOpen || locationModalOpen || downloadModalOpen) return;
  if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    event.preventDefault();
    stepLightbox(event.key === "ArrowLeft" ? -1 : 1);
    return;
  }
  if (event.key === "Tab") trapLightboxFocus(event);
});

async function checkSession() {
  try {
    await api("/api/session");
    showApp();
  } catch {
    showLogin();
  }
}

checkSession();
