const $ = (id) => document.getElementById(id);
const PAGE_SIZE = 100;
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_BATCH_BYTES = 80 * 1024 * 1024;
const MAX_BATCH_FILES = 20;
const ALLOWED_EXTENSIONS = new Set(["jpg", "jpeg", "png", "webp", "cr2", "heic", "heif"]);

let currentPage = 0;
let hasNextPage = false;
let pollTimer = null;
let currentPhotos = [];
const selectedIds = new Set();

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
  closeLightbox();
  selectedIds.clear();
  currentPhotos = [];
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

async function loadPhotos(page = 0, preserveSelection = false) {
  const keyword = $("search-input").value.trim();
  const format = $("format-filter").value;
  const params = new URLSearchParams();
  if (keyword) params.set("keyword", keyword);
  if (format) params.set("format", format);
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
    grid.innerHTML = '<p class="empty">还没有照片，上传第一张吧 💕</p>';
    return;
  }
  for (const photo of photos) {
    const card = document.createElement("figure");
    card.className = "photo-card";

    const actions = document.createElement("div");
    actions.className = "card-actions";
    actions.addEventListener("click", (event) => event.stopPropagation());
    const select = document.createElement("input");
    select.type = "checkbox";
    select.className = "photo-select";
    select.checked = selectedIds.has(photo.id);
    select.addEventListener("change", () => {
      if (select.checked) selectedIds.add(photo.id);
      else selectedIds.delete(photo.id);
      updateSelectionBar();
    });
    const deleteButton = document.createElement("button");
    deleteButton.className = "delete-single";
    deleteButton.textContent = "删除";
    deleteButton.addEventListener("click", () => deletePhoto(photo));
    actions.append(select, deleteButton);
    card.appendChild(actions);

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
    } else if (photo.thumb_url) {
      const img = document.createElement("img");
      img.src = photo.thumb_url;
      img.alt = photo.caption || photo.filename;
      img.loading = "lazy";
      img.addEventListener("error", () => {
        img.replaceWith(createPlaceholder("预览加载失败"));
      });
      if (photo.display_url) {
        card.classList.add("clickable");
        card.addEventListener("click", () => openLightbox(photo));
      }
      card.appendChild(img);
    } else {
      card.appendChild(createPlaceholder("暂无 WebP 预览"));
    }

    const caption = document.createElement("figcaption");
    caption.textContent = [photo.location, photo.caption].filter(Boolean).join(" · ");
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
  const image = $("lightbox-image");
  image.src = photo.display_url;
  image.alt = photo.caption || photo.filename;
  $("lightbox-caption").textContent = [photo.filename, photo.location, photo.caption]
    .filter(Boolean)
    .join(" · ");
  $("lightbox").classList.remove("hidden");
}

function closeLightbox() {
  $("lightbox").classList.add("hidden");
  $("lightbox-image").src = "";
}

function updateSelectionBar() {
  const bar = $("selection-bar");
  bar.classList.toggle("hidden", currentPhotos.length === 0);
  const count = selectedIds.size;
  $("selected-count").textContent = `已选 ${count} 张`;
  $("delete-selected").disabled = count === 0;
  $("download-selected").disabled = count === 0;
  const selectAll = $("select-all");
  const selectedOnPage = currentPhotos.filter((photo) => selectedIds.has(photo.id)).length;
  selectAll.checked = currentPhotos.length > 0 && selectedOnPage === currentPhotos.length;
  selectAll.indeterminate = selectedOnPage > 0 && selectedOnPage < currentPhotos.length;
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
  await loadPhotos(targetPage);
}

async function deletePhoto(photo) {
  if (!confirm(`确定删除「${photo.filename}」吗？删除后无法恢复`)) return;
  setAppError("");
  try {
    await api(`/api/photos/${photo.id}`, { method: "DELETE" });
    selectedIds.delete(photo.id);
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

async function downloadSelected() {
  const ids = Array.from(selectedIds);
  if (!ids.length) return;
  const formats = selectedDownloadFormats();
  if (!formats.length) {
    setAppError("请至少选择一种下载格式");
    return;
  }
  setAppError("");
  setUploadStatus("正在准备下载...");
  try {
    const data = await api("/api/photos/download-links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, formats }),
    });
    const files = data.files || [];
    if (!files.length) throw new Error("没有可下载的照片");
    const zipEntries = [];
    for (const file of files) {
      const res = await fetch(file.url);
      if (!res.ok) throw new Error(`下载失败：${file.filename}`);
      const buffer = await res.arrayBuffer();
      zipEntries.push({ name: file.filename, data: new Uint8Array(buffer) });
    }
    triggerBlobDownload(createZipBlob(zipEntries), "piggyvoyager-photos.zip");
  } catch (err) {
    setAppError(err.message);
  } finally {
    setUploadStatus("");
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

async function uploadBatch(files, batchIndex, batchCount, location, tags, caption) {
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

  setUploadStatus(`上传中（${batchIndex}/${batchCount} 批）...`);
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

  const confirmed = await api("/api/photos/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      items: uploadedItems.map((item) => ({
        photo_id: item.photo_id,
        key: item.key,
        filename: item.filename,
      })),
      location,
      tags,
      caption,
    }),
  });
  for (const item of confirmed.errors) {
    errors.push(`${item.filename}: ${item.message}`);
  }
  return { uploadedCount: confirmed.photos.length, errors };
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
  const location = $("location").value;
  const tags = $("tags").value;
  const caption = $("caption").value;
  let uploadedCount = 0;
  try {
    for (let i = 0; i < batches.length; i += 1) {
      const result = await uploadBatch(batches[i], i + 1, batches.length, location, tags, caption);
      uploadedCount += result.uploadedCount;
      errors.push(...result.errors);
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
$("format-filter").addEventListener("change", search);
$("upload-btn").addEventListener("click", () => $("upload-form").classList.remove("hidden"));
$("cancel-upload").addEventListener("click", hideUploadForm);
$("submit-upload").addEventListener("click", upload);
$("prev-page").addEventListener("click", () => loadPhotos(currentPage - 1));
$("next-page").addEventListener("click", () => loadPhotos(currentPage + 1));
$("select-all").addEventListener("change", toggleSelectAll);
$("delete-selected").addEventListener("click", deleteSelected);
$("download-selected").addEventListener("click", downloadSelected);
$("lightbox-close").addEventListener("click", closeLightbox);
$("lightbox").addEventListener("click", (event) => {
  if (event.target === $("lightbox")) closeLightbox();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeLightbox();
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
