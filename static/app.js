const $ = (id) => document.getElementById(id);
const DEFAULT_PAGE_SIZE = 10;
const PAGE_SIZE_OPTIONS = [10, 20, 50];
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_BATCH_BYTES = 80 * 1024 * 1024;
const MAX_BATCH_FILES = 20;
const ALLOWED_EXTENSIONS = new Set(["jpg", "jpeg", "png", "webp", "cr2", "heic", "heif"]);
const MAPS_SCRIPT_TIMEOUT_MS = 10000;
const DEFAULT_MAP_CENTER = { lat: 20, lng: 0 };
const DEFAULT_MAP_ZOOM = 2;
const OVERVIEW_SLIDE_INTERVAL_MS = 3000;
const OVERVIEW_DOT_LIMIT = 12;
const OVERVIEW_BATCH_SIZE = 5;
const OVERVIEW_PREFETCH_THRESHOLD = 2;
const OVERVIEW_PREFETCH_IMAGE_COUNT = 2;
const OVERVIEW_ALL_KEY = "__all_memories__";
const LOGIN_SPLASH_MIN_MS = 720;
const WELCOME_SPLASH_LOAD_TIMEOUT_MS = 7000;
const WELCOME_IMAGE_TIMEOUT_MS = 5000;
const WELCOME_POSTCARD_LIMIT = 3;
const WELCOME_FALLBACK_FETCH_LIMIT = 6;
const SPLASH_EXIT_MS = 260;
const BACK_TO_TOP_THRESHOLD = 420;
const PET_SIZE = 92;
const PET_MARGIN = 16;
const PET_TOP_MIN = 46;
const PET_BASE_GIF = "/mascots/IMG_3975.gif";
const PET_REACTION_GIFS = [
  "/mascots/IMG_3976.gif",
  "/mascots/IMG_3987.gif",
  "/mascots/IMG_3992.gif",
  "/mascots/IMG_3982.gif",
  "/mascots/IMG_3989.gif",
  "/mascots/IMG_3969.gif",
  "/mascots/IMG_3986.gif",
  "/mascots/IMG_3977.gif",
  "/mascots/IMG_3970.gif",
  "/mascots/IMG_3984.gif",
  "/mascots/IMG_3983.gif",
  "/mascots/IMG_3990.gif",
];
const PET_PHRASES = [
  "粗去玩咯！",
  "今天去哪呀？",
  "拍张照嘛～",
  "贴贴！",
  "下一站出发！",
  "就你？",
  "抱一下～",
  "看镜头！",
  "牵手手～",
  "等等我呀！",
  "这边风景真好！",
  "今天也很喜欢你",
  "拍得好看吗？",
  "歇一会儿吧～",
  "你走慢一点嘛～",
  "风好舒服呀～",
  "一起看日落吧",
  "下次还来这里",
  "快帮我拍一张！",
  "累了要背背～",
  "给你比个心",
  "别乱跑呀～",
  "好想再出去玩！",
  "记得想我哦～",
  "出发啦！",
  "今天也要开心呀",
  "这地方好漂亮！",
  "来，笑一个～",
  "我饿了～",
  "我们去探险吧！",
  "慢点走等等我",
  "和你在一起真好",
  "这里好适合拍照！",
  "看那边！",
  "要休息一下吗？",
  "再逛一会儿吧",
  "回去看照片咯～",
  "今天走好多路呀",
  "抱紧一点～",
  "再拍一张嘛～",
];
const PET_IDLE_REACT_MS = 5000;
const PET_REACTION_MS = 1900;
const PET_HIDDEN_QUERY = "(max-width: 760px), (hover: none) and (pointer: coarse)";
const LOCATION_SEARCH_DEBOUNCE_MS = 350;
const LOCATION_SEARCH_MIN_CHARS = 2;
const MOOD_PRESETS = [
  { name: "开心", icon: "/moods/mood-01.svg" },
  { name: "惊喜", icon: "/moods/mood-02.svg" },
  { name: "心动", icon: "/moods/mood-03.svg" },
  { name: "暖心", icon: "/moods/mood-04.svg" },
  { name: "满意", icon: "/moods/mood-05.svg" },
  { name: "幸运", icon: "/moods/mood-06.svg" },
  { name: "兴奋", icon: "/moods/mood-07.svg" },
  { name: "激动", icon: "/moods/mood-08.svg" },
  { name: "平静", icon: "/moods/mood-09.svg" },
  { name: "一般", icon: "/moods/mood-10.svg" },
  { name: "犯困", icon: "/moods/mood-11.svg" },
  { name: "上头", icon: "/moods/mood-12.svg" },
  { name: "迷茫", icon: "/moods/mood-13.svg" },
  { name: "难过", icon: "/moods/mood-14.svg" },
  { name: "烦躁", icon: "/moods/mood-15.svg" },
  { name: "生气", icon: "/moods/mood-16.svg" },
  { name: "委屈", icon: "/moods/mood-17.svg" },
  { name: "无聊", icon: "/moods/mood-18.svg" },
  { name: "无语", icon: "/moods/mood-19.svg" },
  { name: "尴尬", icon: "/moods/mood-20.svg" },
  { name: "紧张", icon: "/moods/mood-21.svg" },
  { name: "焦虑", icon: "/moods/mood-22.svg" },
  { name: "累瘫", icon: "/moods/mood-23.svg" },
];
const MOOD_CUSTOM_ICON = "/moods/mood-custom.svg";
const HEART_PATH =
  "M12 20.5 C9.8 18.8 4 14.6 4 9.5 C4 6.7 6.1 4.8 8.6 4.8 " +
  "C10.1 4.8 11.3 5.6 12 6.8 C12.7 5.6 13.9 4.8 15.4 4.8 " +
  "C17.9 4.8 20 6.7 20 9.5 C20 14.6 14.2 18.8 12 20.5 Z";
const OVERVIEW_MAP_STYLES = [
  { elementType: "geometry", stylers: [{ color: "#f5fbfd" }] },
  { elementType: "labels.text.fill", stylers: [{ color: "#5a6e70" }] },
  { elementType: "labels.text.stroke", stylers: [{ color: "#ffffff" }] },
  {
    featureType: "administrative.country",
    elementType: "geometry.stroke",
    stylers: [{ color: "#cfe3df" }],
  },
  { featureType: "landscape.natural", elementType: "geometry", stylers: [{ color: "#e9f5df" }] },
  { featureType: "poi", stylers: [{ visibility: "off" }] },
  { featureType: "road", elementType: "geometry", stylers: [{ color: "#ffffff" }] },
  { featureType: "road", elementType: "labels", stylers: [{ visibility: "off" }] },
  { featureType: "transit", stylers: [{ visibility: "off" }] },
  { featureType: "water", elementType: "geometry", stylers: [{ color: "#cfeffa" }] },
];

let currentPage = 0;
let pageSize = DEFAULT_PAGE_SIZE;
let totalPhotoCount = null;
let hasNextPage = false;
let pollTimer = null;
let currentPhotos = [];
let photosLoadedKey = null;
let photosLoadToken = 0;
let places = [];
let activePlace = null;
let placesView = "overview";
let hiddenViewActive = false;
let organizeMode = false;
let overviewMap = null;
let overviewMaps = null;
let overviewMapPromise = null;
let overviewMapState = "idle";
let overviewRenderedZoom = null;
let overviewMarkers = [];
let overviewLoadedKey = null;
let overviewLoadedCover = "";
let overviewLoadedComplete = false;
let overviewDetailToken = 0;
let overviewLoader = null;
let overviewSlidePhotos = [];
let overviewSlideIndex = 0;
let overviewSlideTimer = null;
let overviewStepAfterLoad = 0;
let overviewSlideshowHovered = false;
let overviewSlideshowFocused = false;
const overviewPrefetchedImages = new Map();
let lightboxPhoto = null;
let lightboxPhotos = [];
let lightboxIndex = -1;
let lightboxReturnFocus = null;
let lightboxTouchStart = null;
let downloadBusy = false;
let downloadModalReturnFocus = null;
let uploadBusy = false;
let uploadProgressState = null;
let uploadProgressFrame = null;
let toastTimer = null;
let mapsConfigPromise = null;
let mapsLoadPromise = null;
let splashMode = null;
let splashAdvance = null;
let splashHideTimer = null;
let welcomeSplashTimer = null;
let welcomeSplashToken = 0;
let backToTopVisible = false;
let backToTopFrame = null;
const desktopPetState = {
  el: $("desktop-pet"),
  image: $("desktop-pet-image"),
  bubble: $("desktop-pet-bubble"),
  active: false,
  placed: false,
  preloaded: false,
  dragging: false,
  x: 0,
  y: 0,
  offsetX: 0,
  offsetY: 0,
  downX: 0,
  downY: 0,
  moveTimer: null,
  reactionTimer: null,
  autoReactTimer: null,
  speechTimer: null,
  heartTimer: null,
  preloadTimer: null,
};
const petHiddenQuery = window.matchMedia ? window.matchMedia(PET_HIDDEN_QUERY) : null;
const selectedIds = new Set();
let uploadMoodPicker = null;
let editMoodPicker = null;
const prefetchedImages = new Map();
const pendingFavoriteIds = new Set();
let selectedFavoritePending = false;
let placesRefreshTimer = null;
const locationEditor = {
  ids: [],
  geo: null,
  source: "manual",
  map: null,
  marker: null,
  session: 0,
  reverseToken: 0,
  searchToken: 0,
  searchTimer: null,
};

async function requestApi(path, options = {}) {
  const res = await fetch(path, options);
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const message = (body && body.error && body.error.message) || "请求失败";
    if (res.status === 401 && !path.startsWith("/api/login") && path !== "/api/session") {
      showLogin();
    }
    throw new Error(message);
  }
  return { data: body ? body.data : null, response: res };
}

async function api(path, options = {}) {
  const { data } = await requestApi(path, options);
  return data;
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

function prefersReducedMotion() {
  return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
}

function updateBackToTopVisibility() {
  const canShow =
    splashMode === null &&
    !$("app-view").classList.contains("hidden") &&
    window.scrollY > BACK_TO_TOP_THRESHOLD;
  if (canShow === backToTopVisible) return;
  backToTopVisible = canShow;
  $("back-to-top").classList.toggle("hidden", !canShow);
}

function scheduleBackToTopUpdate() {
  if (backToTopFrame !== null) return;
  backToTopFrame = requestAnimationFrame(() => {
    backToTopFrame = null;
    updateBackToTopVisibility();
  });
}

function scrollPageToTop() {
  if (prefersReducedMotion()) {
    window.scrollTo(0, 0);
  } else {
    window.scrollTo({ top: 0, left: 0, behavior: "smooth" });
  }
}

function heartIcon(filled) {
  const fill = filled ? "currentColor" : "none";
  return (
    `<svg class="heart-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">` +
    `<path d="${HEART_PATH}" fill="${fill}" stroke="currentColor" ` +
    `stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`
  );
}

function getPhotoMood(photo) {
  if (!Array.isArray(photo.tags)) return "";
  const first = photo.tags.find((tag) => typeof tag === "string" && tag.trim());
  return first ? first.trim() : "";
}

function moodIconFor(name) {
  const preset = MOOD_PRESETS.find((item) => item.name === name);
  return preset ? preset.icon : MOOD_CUSTOM_ICON;
}

function renderPhotoMoodRow(element, mood) {
  element.innerHTML = "";
  if (!mood) return;
  const image = document.createElement("img");
  image.className = "photo-mood-icon";
  image.src = moodIconFor(mood);
  image.alt = "";
  const label = document.createElement("span");
  label.className = "photo-mood-name";
  label.textContent = mood;
  element.append(image, label);
}

function splashDuration(ms, reducedMs = 300) {
  return prefersReducedMotion() ? Math.min(ms, reducedMs) : ms;
}

function setSplashMode(mode) {
  if (splashHideTimer) {
    clearTimeout(splashHideTimer);
    splashHideTimer = null;
  }
  splashMode = mode;
  const screen = $("splash-screen");
  document.body.classList.add("splash-active");
  screen.classList.remove("hidden", "splash-leaving");
  screen.setAttribute("aria-hidden", "false");
  $("login-splash").classList.toggle("hidden", mode !== "login");
  $("welcome-splash").classList.toggle("hidden", mode !== "welcome");
}

function waitSplashAdvance(ms) {
  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (splashAdvance === finish) splashAdvance = null;
      resolve();
    };
    const timer = setTimeout(finish, splashDuration(ms, 240));
    splashAdvance = finish;
  });
}

function hideSplash() {
  const screen = $("splash-screen");
  splashMode = null;
  splashAdvance = null;
  updateBackToTopVisibility();
  if (screen.classList.contains("hidden")) {
    document.body.classList.remove("splash-active");
    return;
  }
  if (splashHideTimer) clearTimeout(splashHideTimer);
  screen.classList.add("splash-leaving");
  screen.setAttribute("aria-hidden", "true");
  splashHideTimer = setTimeout(() => {
    splashHideTimer = null;
    screen.classList.add("hidden");
    screen.classList.remove("splash-leaving");
    document.body.classList.remove("splash-active");
  }, splashDuration(SPLASH_EXIT_MS, 20));
}

function skipSplash() {
  if (splashAdvance) splashAdvance();
}

function finishWelcomeSplash() {
  welcomeSplashToken += 1;
  if (welcomeSplashTimer) {
    clearTimeout(welcomeSplashTimer);
    welcomeSplashTimer = null;
  }
  splashAdvance = null;
  hideSplash();
}

function shuffleList(items) {
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

function previewablePhotos(photos) {
  return photos.filter((photo) => photo.thumb_url || photo.display_url);
}

function preloadImageUrl(url) {
  if (!url || prefetchedImages.has(url)) return;
  const image = new Image();
  image.src = url;
  prefetchedImages.set(url, image);
}

function prefetchHomeCriticalImages(photos) {
  const urls = new Set();
  for (const place of namedPlaces().slice(0, 4)) {
    if (place.cover_thumb_url) urls.add(place.cover_thumb_url);
  }
  for (const photo of (photos || []).slice(0, 8)) {
    const url = photo.thumb_url || photo.display_url;
    if (url) urls.add(url);
  }
  for (const url of urls) preloadImageUrl(url);
}

function startHomeLoad() {
  ensureRuntimeConfig();
  return loadPlaces({ silent: true }).then(() => {
    prefetchHomeCriticalImages([]);
  });
}

function schedulePlacesRefresh() {
  if (placesRefreshTimer) clearTimeout(placesRefreshTimer);
  placesRefreshTimer = setTimeout(() => {
    placesRefreshTimer = null;
    loadPlaces({ silent: true });
  }, 250);
}

async function fetchWelcomeSplashPhotos() {
  const selected = [];
  try {
    const favorites =
      (await api(
        `/api/photos?favorite=true&limit=${WELCOME_POSTCARD_LIMIT}&offset=0`,
      )) || [];
    selected.push(...shuffleList(previewablePhotos(favorites)).slice(0, WELCOME_POSTCARD_LIMIT));
  } catch {
    // Fall back to recent photos when favorites are unavailable.
  }
  if (selected.length === WELCOME_POSTCARD_LIMIT) return selected;
  let photos = [];
  try {
    photos =
      (await api(`/api/photos?limit=${WELCOME_FALLBACK_FETCH_LIMIT}&offset=0`)) || [];
  } catch {
    photos = [];
  }
  const selectedIds = new Set(selected.map((photo) => photo.id));
  const fallback = shuffleList(
    previewablePhotos(photos).filter((photo) => !selectedIds.has(photo.id)),
  );
  selected.push(...fallback.slice(0, WELCOME_POSTCARD_LIMIT - selected.length));
  return selected;
}

function preloadWelcomeSplashImage(photo) {
  const source = photo.display_url || photo.thumb_url;
  if (!source) return Promise.resolve(false);
  return new Promise((resolve) => {
    let settled = false;
    let timer = null;
    const image = new Image();
    const finish = (loaded) => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      image.onload = null;
      image.onerror = null;
      resolve(loaded);
    };
    timer = setTimeout(() => finish(false), WELCOME_IMAGE_TIMEOUT_MS);
    image.onload = () => finish(true);
    image.onerror = () => finish(false);
    image.src = source;
  });
}

async function preloadWelcomeSplashPhotos(photos) {
  const results = await Promise.all(
    photos.map(async (photo) => ({
      photo,
      loaded: await preloadWelcomeSplashImage(photo),
    })),
  );
  return results.filter((item) => item.loaded).map((item) => item.photo);
}

function renderWelcomeSplashPhotos(photos) {
  const container = $("welcome-splash-photos");
  container.innerHTML = "";
  if (!photos.length) {
    container.classList.add("hidden");
    return;
  }
  container.classList.remove("hidden");
  for (const photo of photos) {
    const card = document.createElement("figure");
    card.className = "splash-postcard";
    const image = document.createElement("img");
    image.src = photo.display_url || photo.thumb_url;
    image.alt = "";
    card.appendChild(image);
    if (photo.favorite) {
      const favorite = document.createElement("span");
      favorite.className = "splash-postcard-favorite";
      favorite.innerHTML = heartIcon(true);
      card.appendChild(favorite);
    }
    const caption = document.createElement("figcaption");
    caption.className = "splash-postcard-caption";
    const captionText = photo.caption || photo.location || "我们的旅行回忆";
    const text = document.createElement("span");
    text.className = "splash-postcard-text";
    text.textContent = captionText;
    caption.appendChild(text);
    const location = photo.location && photo.location !== captionText ? photo.location : "";
    const metaText = [location, formatPhotoDate(photo.created_at)].filter(Boolean).join(" · ");
    if (metaText) {
      const meta = document.createElement("span");
      meta.className = "splash-postcard-meta";
      meta.textContent = metaText;
      caption.appendChild(meta);
    }
    card.appendChild(caption);
    container.appendChild(card);
  }
}

function setWelcomeSplashLoading() {
  const enter = $("welcome-splash-enter");
  enter.disabled = true;
  enter.classList.remove("ready");
  enter.textContent = "正在翻开我们的相册…";
}

function setWelcomeSplashReady() {
  const enter = $("welcome-splash-enter");
  enter.disabled = false;
  enter.classList.add("ready");
  enter.textContent = "进入我们的相册";
}

function showWelcomeSplash() {
  const token = ++welcomeSplashToken;
  if (welcomeSplashTimer) clearTimeout(welcomeSplashTimer);
  setSplashMode("welcome");
  const photos = $("welcome-splash-photos");
  photos.innerHTML = "";
  photos.classList.add("hidden");
  setWelcomeSplashLoading();
  const loadPhotos = fetchWelcomeSplashPhotos()
    .then((items) => preloadWelcomeSplashPhotos(items))
    .catch(() => []);
  const timeout = new Promise((resolve) => {
    welcomeSplashTimer = setTimeout(() => {
      welcomeSplashTimer = null;
      resolve(null);
    }, WELCOME_SPLASH_LOAD_TIMEOUT_MS);
  });
  Promise.race([loadPhotos, timeout]).then((items) => {
    if (token !== welcomeSplashToken || splashMode !== "welcome") return;
    if (welcomeSplashTimer) {
      clearTimeout(welcomeSplashTimer);
      welcomeSplashTimer = null;
    }
    renderWelcomeSplashPhotos(items || []);
    setWelcomeSplashReady();
  });
}

function clampPetPosition(x, y) {
  const maxX = Math.max(PET_MARGIN, window.innerWidth - PET_SIZE - PET_MARGIN);
  const maxY = Math.max(PET_TOP_MIN, window.innerHeight - PET_SIZE - PET_MARGIN);
  return {
    x: Math.min(Math.max(PET_MARGIN, x), maxX),
    y: Math.min(Math.max(PET_TOP_MIN, y), maxY),
  };
}

function setPetGif(src) {
  const pet = desktopPetState;
  if (pet.image.getAttribute("src") === src) return;
  pet.image.src = src;
}

function preloadPetReactions() {
  for (const src of PET_REACTION_GIFS) {
    const image = new Image();
    image.src = src;
  }
}

function schedulePetMove(delay = 0) {
  const pet = desktopPetState;
  clearTimeout(pet.moveTimer);
  pet.moveTimer = null;
  if (!pet.active || petHiddenQuery?.matches || prefersReducedMotion()) return;
  pet.moveTimer = setTimeout(roamPet, delay);
}

function roamPet() {
  const pet = desktopPetState;
  if (!pet.active || pet.dragging || petHiddenQuery?.matches || prefersReducedMotion()) return;
  if (document.hidden) {
    schedulePetMove(1500);
    return;
  }
  const maxX = Math.max(PET_MARGIN, window.innerWidth - PET_SIZE - PET_MARGIN);
  const maxY = Math.max(PET_TOP_MIN, window.innerHeight - PET_SIZE - PET_MARGIN);
  const dest = {
    x: PET_MARGIN + Math.random() * Math.max(0, maxX - PET_MARGIN),
    y: PET_TOP_MIN + Math.random() * Math.max(0, maxY - PET_TOP_MIN),
  };
  const dx = dest.x - pet.x;
  const distance = Math.hypot(dx, dest.y - pet.y);
  const duration = Math.max(1400, Math.min(5200, distance * 8));
  pet.x = dest.x;
  pet.y = dest.y;
  pet.el.style.setProperty("--pet-flip", dx < 0 ? "1" : "-1");
  pet.el.style.transition = `transform ${duration}ms cubic-bezier(0.4, 0, 0.2, 1), opacity 0.25s ease, visibility 0.25s ease`;
  pet.el.style.transform = `translate(${pet.x}px, ${pet.y}px)`;
  schedulePetMove(duration + 700 + Math.random() * 2200);
}

function showPetSpeech(text) {
  const pet = desktopPetState;
  pet.bubble.textContent = text;
  pet.el.classList.add("speaking");
  clearTimeout(pet.speechTimer);
  pet.speechTimer = setTimeout(() => pet.el.classList.remove("speaking"), 1800);
}

function clearPetAutoReact() {
  const pet = desktopPetState;
  clearTimeout(pet.autoReactTimer);
  pet.autoReactTimer = null;
}

function schedulePetAutoReact() {
  const pet = desktopPetState;
  clearPetAutoReact();
  if (
    !pet.active ||
    pet.dragging ||
    document.hidden ||
    (petHiddenQuery && petHiddenQuery.matches) ||
    prefersReducedMotion()
  ) {
    return;
  }
  pet.autoReactTimer = setTimeout(() => {
    pet.autoReactTimer = null;
    if (
      !pet.active ||
      pet.dragging ||
      document.hidden ||
      (petHiddenQuery && petHiddenQuery.matches) ||
      prefersReducedMotion()
    ) {
      return;
    }
    autoSwitchDesktopPet();
  }, PET_IDLE_REACT_MS);
}

function randomPetPhrase() {
  return PET_PHRASES[Math.floor(Math.random() * PET_PHRASES.length)];
}

function showPetHeart() {
  const pet = desktopPetState;
  pet.el.classList.remove("heart");
  void pet.el.offsetWidth;
  pet.el.classList.add("heart");
  clearTimeout(pet.heartTimer);
  pet.heartTimer = setTimeout(() => pet.el.classList.remove("heart"), 1000);
}

function randomPetReaction() {
  const current = desktopPetState.image.getAttribute("src");
  const candidates = PET_REACTION_GIFS.filter((src) => src !== current);
  const pool = candidates.length ? candidates : PET_REACTION_GIFS;
  return pool[Math.floor(Math.random() * pool.length)];
}

function randomPetAutoGif() {
  const current = desktopPetState.image.getAttribute("src");
  const pool = [PET_BASE_GIF, ...PET_REACTION_GIFS];
  const candidates = pool.filter((src) => src !== current);
  return candidates[Math.floor(Math.random() * candidates.length)];
}

function autoSwitchDesktopPet() {
  const pet = desktopPetState;
  if (!pet.active) return;
  showPetSpeech(randomPetPhrase());
  if (prefersReducedMotion()) return;
  clearTimeout(pet.reactionTimer);
  pet.reactionTimer = null;
  setPetGif(randomPetAutoGif());
  showPetHeart();
  schedulePetAutoReact();
}

function reactDesktopPet() {
  const pet = desktopPetState;
  if (!pet.active) return;
  showPetSpeech(randomPetPhrase());
  if (prefersReducedMotion()) return;
  setPetGif(randomPetReaction());
  showPetHeart();
  clearTimeout(pet.reactionTimer);
  pet.reactionTimer = setTimeout(() => {
    if (pet.active) setPetGif(PET_BASE_GIF);
  }, PET_REACTION_MS);
  schedulePetAutoReact();
}

function activateDesktopPet() {
  const pet = desktopPetState;
  if (!pet.el || (petHiddenQuery && petHiddenQuery.matches)) return;
  if (pet.active) return;
  pet.active = true;
  setPetGif(PET_BASE_GIF);
  if (!pet.placed) {
    const pos = clampPetPosition(
      window.innerWidth - PET_SIZE - 28,
      window.innerHeight - PET_SIZE - 28,
    );
    pet.x = pos.x;
    pet.y = pos.y;
    pet.placed = true;
  } else {
    const pos = clampPetPosition(pet.x, pet.y);
    pet.x = pos.x;
    pet.y = pos.y;
  }
  pet.el.style.transition = "";
  pet.el.style.transform = `translate(${pet.x}px, ${pet.y}px)`;
  pet.el.classList.add("visible");
  if (!pet.preloaded) {
    pet.preloaded = true;
    pet.preloadTimer = setTimeout(preloadPetReactions, 1800);
  }
  schedulePetMove(900 + Math.random() * 600);
  schedulePetAutoReact();
}

function deactivateDesktopPet() {
  const pet = desktopPetState;
  pet.active = false;
  pet.dragging = false;
  clearTimeout(pet.moveTimer);
  pet.moveTimer = null;
  clearTimeout(pet.reactionTimer);
  pet.reactionTimer = null;
  clearPetAutoReact();
  clearTimeout(pet.speechTimer);
  pet.speechTimer = null;
  clearTimeout(pet.heartTimer);
  pet.heartTimer = null;
  clearTimeout(pet.preloadTimer);
  pet.preloadTimer = null;
  pet.el.style.transition = "";
  pet.el.classList.remove("visible", "speaking", "heart", "dragging");
  pet.bubble.textContent = "";
}

function handlePetPointerDown(event) {
  const pet = desktopPetState;
  if (!pet.active) return;
  if (event.pointerType === "mouse" && event.button !== 0) return;
  pet.dragging = true;
  pet.el.setPointerCapture?.(event.pointerId);
  const rect = pet.el.getBoundingClientRect();
  const pos = clampPetPosition(rect.left, rect.top);
  pet.x = pos.x;
  pet.y = pos.y;
  pet.offsetX = event.clientX - rect.left;
  pet.offsetY = event.clientY - rect.top;
  pet.downX = event.clientX;
  pet.downY = event.clientY;
  pet.el.style.transition = "none";
  pet.el.style.transform = `translate(${pet.x}px, ${pet.y}px)`;
  pet.el.classList.add("dragging");
  clearTimeout(pet.moveTimer);
  pet.moveTimer = null;
  clearPetAutoReact();
}

function handlePetPointerMove(event) {
  const pet = desktopPetState;
  if (!pet.dragging) return;
  const pos = clampPetPosition(event.clientX - pet.offsetX, event.clientY - pet.offsetY);
  pet.x = pos.x;
  pet.y = pos.y;
  pet.el.style.transform = `translate(${pet.x}px, ${pet.y}px)`;
}

function handlePetPointerUp(event) {
  const pet = desktopPetState;
  if (!pet.dragging) return;
  pet.dragging = false;
  pet.el.releasePointerCapture?.(event.pointerId);
  pet.el.classList.remove("dragging");
  const moved = Math.hypot(event.clientX - pet.downX, event.clientY - pet.downY);
  if (moved < 5) {
    reactDesktopPet();
    schedulePetMove(PET_REACTION_MS);
  } else {
    schedulePetMove(900);
  }
  schedulePetAutoReact();
}

function handlePetPointerCancel() {
  const pet = desktopPetState;
  if (!pet.dragging) return;
  pet.dragging = false;
  pet.el.classList.remove("dragging");
  schedulePetMove(900);
  schedulePetAutoReact();
}

function initDesktopPet() {
  const pet = desktopPetState;
  if (!pet.el) return;
  pet.el.addEventListener("pointerdown", handlePetPointerDown);
  pet.el.addEventListener("pointermove", handlePetPointerMove);
  pet.el.addEventListener("pointerup", handlePetPointerUp);
  pet.el.addEventListener("pointercancel", handlePetPointerCancel);
  document.addEventListener("visibilitychange", () => {
    if (!pet.active) return;
    if (document.hidden) {
      clearTimeout(pet.moveTimer);
      pet.moveTimer = null;
      clearPetAutoReact();
      return;
    }
    schedulePetMove(1200);
    schedulePetAutoReact();
  });
  window.addEventListener("resize", () => {
    if (!pet.active) return;
    const pos = clampPetPosition(pet.x, pet.y);
    pet.x = pos.x;
    pet.y = pos.y;
    pet.el.style.transition = "none";
    pet.el.style.transform = `translate(${pet.x}px, ${pet.y}px)`;
  });
  if (petHiddenQuery) {
    const handleChange = () => {
      if (petHiddenQuery.matches) {
        deactivateDesktopPet();
        return;
      }
      if (!$("app-view").classList.contains("hidden")) activateDesktopPet();
    };
    if (petHiddenQuery.addEventListener) petHiddenQuery.addEventListener("change", handleChange);
    else if (petHiddenQuery.addListener) petHiddenQuery.addListener(handleChange);
  }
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
  if (splashMode === "welcome") finishWelcomeSplash();
  deactivateDesktopPet();
  clearPoll();
  if (placesRefreshTimer) {
    clearTimeout(placesRefreshTimer);
    placesRefreshTimer = null;
  }
  prefetchedImages.clear();
  pendingFavoriteIds.clear();
  selectedFavoritePending = false;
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
  stopOverviewSlideshow();
  overviewDetailToken += 1;
  overviewLoader = null;
  overviewSlidePhotos = [];
  overviewSlideIndex = 0;
  overviewStepAfterLoad = 0;
  clearOverviewPrefetchedImages();
  overviewLoadedKey = null;
  overviewLoadedCover = "";
  overviewLoadedComplete = false;
  overviewRenderedZoom = null;
  placesView = "overview";
  updatePlacesViewButtons();
  clearOverviewMarkers();
  mapsConfigPromise = null;
  selectedIds.clear();
  currentPage = 0;
  pageSize = DEFAULT_PAGE_SIZE;
  totalPhotoCount = null;
  hasNextPage = false;
  currentPhotos = [];
  photosLoadedKey = null;
  photosLoadToken += 1;
  $("page-size").value = String(DEFAULT_PAGE_SIZE);
  places = [];
  activePlace = null;
  hiddenViewActive = false;
  updateHiddenPhotosToggle();
  updatePlacesViewVisibility();
  showPasswordStep();
  $("login-view").classList.remove("hidden");
  $("app-view").classList.add("hidden");
  updateBackToTopVisibility();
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

function showApp(options = {}) {
  $("login-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  activePlace = null;
  startHomeLoad();
  activateDesktopPet();
  if (options.welcomeSplash) {
    showWelcomeSplash();
  } else if (options.hideSplash !== false) {
    hideSplash();
  }
  updateBackToTopVisibility();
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
    showApp({ welcomeSplash: true });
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
    showApp({ welcomeSplash: true });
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

function placeKey(place) {
  return place.location === null ? "__unplaced__" : place.location;
}

function activePhotoKey() {
  const selection = activePlace ? placeKey(activePlace) : OVERVIEW_ALL_KEY;
  return `${hiddenViewActive ? "hidden" : "visible"}:${selection}`;
}

function overviewSelectionKey() {
  return activePlace && activePlace.location !== null ? activePlace.location : null;
}

function overviewSelectedPlace() {
  const location = overviewSelectionKey();
  if (location === null) return null;
  return namedPlaces().find((place) => place.location === location) || null;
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

function updateHiddenPhotosToggle() {
  const button = $("hidden-photos-toggle");
  if (!button) return;
  button.textContent = hiddenViewActive ? "返回正常照片" : "隐藏照片";
  button.setAttribute("aria-pressed", String(hiddenViewActive));
}

function setHiddenViewActive(active) {
  const next = Boolean(active);
  if (next === hiddenViewActive) return;
  hiddenViewActive = next;
  selectedIds.clear();
  updateHiddenPhotosToggle();
  renderPlaceSelection();
  if (placesView === "cards") loadPhotos(0);
  else updateSelectionBar();
}

function renderPlaceSelection() {
  const selectionTitle = activePlace
    ? activePlace.location || "未标记地点"
    : "全部回忆";
  $("photos-title").textContent = hiddenViewActive
    ? activePlace
      ? `${selectionTitle} · 隐藏照片`
      : "隐藏照片"
    : selectionTitle;
  renderPlaces();
}

function renderPlaces() {
  const grid = $("places-grid");
  grid.innerHTML = "";
  if (places.length > 0) {
    const allCard = document.createElement("button");
    allCard.type = "button";
    allCard.className = "place-card place-card-all";
    if (activePlace === null) allCard.classList.add("active");
    const allCover = document.createElement("div");
    allCover.className = "place-cover";
    allCover.textContent = "全部";
    const allInfo = document.createElement("div");
    allInfo.className = "place-info";
    const allName = document.createElement("span");
    allName.className = "place-name";
    allName.textContent = "全部回忆";
    const allMeta = document.createElement("span");
    allMeta.className = "place-meta";
    allMeta.textContent = [`${totalOverviewPhotos()} 张`, formatOverviewAllDates()]
      .filter(Boolean)
      .join(" · ");
    allInfo.append(allName, allMeta);
    allCard.append(allCover, allInfo);
    allCard.addEventListener("click", () => selectPlace(null, { fromCards: true }));
    grid.appendChild(allCard);
  }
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
    card.addEventListener("click", () => selectPlace(place, { fromCards: true }));
    grid.appendChild(card);
  }
  updatePlacesViewVisibility();
}

function selectPlace(place, options = {}) {
  const nextPlace = place || null;
  const nextKey = nextPlace ? placeKey(nextPlace) : OVERVIEW_ALL_KEY;
  const currentKey = activePlace ? placeKey(activePlace) : OVERVIEW_ALL_KEY;
  const changed = nextKey !== currentKey;
  if (!changed && placesView === "cards") return;
  activePlace = nextPlace;
  if (changed) renderPlaceSelection();
  if (placesView === "overview") {
    refreshOverview();
    if (options.scrollDetail && window.matchMedia("(max-width: 960px)").matches) {
      $("overview-detail").scrollIntoView({
        block: "start",
        behavior: prefersReducedMotion() ? "auto" : "smooth",
      });
    }
    return;
  }
  if (changed) loadPhotos(0);
}

function ensurePhotoListForSelection() {
  if (photosLoadedKey === activePhotoKey()) {
    schedulePhotoPoll();
    return;
  }
  loadPhotos(0);
}

async function loadPlaces(options = {}) {
  try {
    const data = await api("/api/places");
    places = (data && data.places) || [];
    let selectionFellBack = false;
    if (activePlace) {
      const selectedKey = placeKey(activePlace);
      const replacement = places.find((place) => placeKey(place) === selectedKey) || null;
      selectionFellBack = replacement === null;
      activePlace = replacement;
    }
    renderPlaceSelection();
    refreshOverview();
    if (placesView === "cards" && selectionFellBack) loadPhotos(0);
    return places;
  } catch (err) {
    if (!options.silent) setAppError(err.message);
    return [];
  }
}

function namedPlaces() {
  return places.filter((place) => place.location !== null);
}

function updatePlacesViewButtons() {
  const overview = placesView === "overview";
  $("places-view-cards").classList.toggle("active", !overview);
  $("places-view-cards").setAttribute("aria-pressed", String(!overview));
  $("places-view-overview").classList.toggle("active", overview);
  $("places-view-overview").setAttribute("aria-pressed", String(overview));
}

function updatePlacesViewVisibility() {
  const hasPlaces = places.length > 0;
  $("places-view-switch").classList.toggle("hidden", !hasPlaces);
  const overview = placesView === "overview" && hasPlaces;
  $("places-grid").classList.toggle("hidden", overview || !hasPlaces);
  $("places-empty").classList.toggle("hidden", overview || hasPlaces);
  $("places-overview").classList.toggle("hidden", !overview);
  $("photos-section").classList.toggle("hidden", placesView !== "cards");
}

function setPlacesView(view) {
  placesView = view === "overview" ? "overview" : "cards";
  updatePlacesViewButtons();
  updatePlacesViewVisibility();
  if (placesView === "overview") {
    if (hiddenViewActive) {
      hiddenViewActive = false;
      updateHiddenPhotosToggle();
      renderPlaceSelection();
    }
    if (activePlace && activePlace.location === null) {
      activePlace = null;
      renderPlaceSelection();
    }
    clearPoll();
    overviewSlideshowHovered = false;
    overviewSlideshowFocused = false;
    refreshOverview();
    return;
  }
  stopOverviewSlideshow();
  overviewDetailToken += 1;
  if (!overviewLoadedComplete) {
    overviewLoader = null;
    overviewLoadedKey = null;
    overviewLoadedCover = "";
    overviewStepAfterLoad = 0;
  }
  renderPlaceSelection();
  ensurePhotoListForSelection();
}

function totalOverviewPhotos() {
  return places.reduce((sum, place) => sum + place.photo_count, 0);
}

function overviewAllSignature() {
  const covers = places.map((place) => place.cover_thumb_url || "").join("|");
  return `${totalOverviewPhotos()}:${covers}`;
}

function refreshOverview() {
  renderOverviewStats();
  if (placesView !== "overview" || places.length === 0) {
    stopOverviewSlideshow();
    return;
  }
  const named = namedPlaces();
  const selected = overviewSelectedPlace();
  const targetKey = selected ? selected.location : OVERVIEW_ALL_KEY;
  const targetSignature = selected ? selected.cover_thumb_url || "" : overviewAllSignature();
  const loaded =
    overviewLoadedComplete &&
    overviewLoadedKey === targetKey &&
    overviewLoadedCover === targetSignature;
  if (!loaded) {
    selectOverviewTarget(selected, {
      preserveSlide: overviewLoadedComplete && overviewLoadedKey === targetKey,
    });
  } else {
    updateOverviewDetailMeta(selected);
    updateOverviewPinSelection();
    if (!overviewSlideTimer) startOverviewSlideshow();
    maybePrefetchOverview();
    prefetchOverviewImages();
  }
  if (named.some((place) => place.geo)) {
    ensureOverviewMap();
  } else {
    setOverviewMapState("empty");
  }
}

function renderOverviewStats() {
  const named = namedPlaces();
  const totalPhotos = totalOverviewPhotos();
  const unplacedPhotos = places
    .filter((place) => place.location === null)
    .reduce((sum, place) => sum + place.photo_count, 0);
  $("overview-stat-places").textContent = String(named.length);
  $("overview-stat-photos").textContent = String(totalPhotos);
  $("overview-stat-range").textContent = formatOverviewRange(places);
  $("overview-stat-unplaced").textContent = String(unplacedPhotos);
}

function formatOverviewRange(placeList) {
  const times = [];
  for (const place of placeList) {
    for (const value of [place.start_at, place.end_at]) {
      if (!value) continue;
      const date = new Date(value);
      if (!Number.isNaN(date.getTime())) times.push(date.getTime());
    }
  }
  if (!times.length) return "—";
  const minYear = new Date(Math.min(...times)).getFullYear();
  const maxYear = new Date(Math.max(...times)).getFullYear();
  return minYear === maxYear ? String(minYear) : `${minYear} – ${maxYear}`;
}

function formatOverviewAllDates() {
  let earliest = null;
  let latest = null;
  for (const place of places) {
    for (const value of [place.start_at, place.end_at]) {
      if (!value) continue;
      const time = new Date(value).getTime();
      if (Number.isNaN(time)) continue;
      if (earliest === null || time < earliest.time) earliest = { time, value };
      if (latest === null || time > latest.time) latest = { time, value };
    }
  }
  if (!earliest || !latest) return "";
  return formatPlaceDates({ start_at: earliest.value, end_at: latest.value });
}

function updateOverviewDetailMeta(place) {
  const kicker = $("overview-detail-kicker");
  if (!place) {
    kicker.textContent = "ALL OUR MEMORIES";
    $("overview-detail-title").textContent = "全部回忆";
    $("overview-detail-date").textContent = formatOverviewAllDates() || "日期未记录";
    $("overview-detail-count").textContent = `${totalOverviewPhotos()} 张照片`;
    $("overview-view-photos").textContent = "查看全部照片";
    return;
  }
  kicker.textContent = "ONE PLACE, MANY MEMORIES";
  $("overview-detail-title").textContent = place.location || "未标记地点";
  $("overview-detail-date").textContent = formatPlaceDates(place) || "日期未记录";
  $("overview-detail-count").textContent = `${place.photo_count} 张照片`;
  $("overview-view-photos").textContent = `查看这 ${place.photo_count} 张照片`;
}

function renderOverviewDetailShell(place) {
  $("overview-detail-empty").classList.add("hidden");
  $("overview-detail-content").classList.remove("hidden");
  updateOverviewDetailMeta(place);
  $("overview-detail-note").textContent = "正在翻找这段旅途的照片…";
  const image = $("overview-slide-image");
  image.classList.add("hidden");
  image.classList.remove("visible");
  image.removeAttribute("src");
  const placeholder = $("overview-slide-placeholder");
  placeholder.textContent = "加载中…";
  placeholder.classList.remove("hidden");
  $("overview-slide-prev").classList.add("hidden");
  $("overview-slide-next").classList.add("hidden");
  $("overview-slide-dots").innerHTML = "";
  $("overview-slide-dots").classList.add("hidden");
  $("overview-slide-progress").classList.add("hidden");
}

function createOverviewLoader(place, preservePhotoId = null) {
  return {
    place,
    phase: place ? "favorites" : "all",
    offset: 0,
    loading: false,
    exhausted: false,
    seenIds: new Set(),
    pendingPhotos: [],
    rawPhotoCount: 0,
    firstRawCaption: "",
    preservePhotoId,
  };
}

function buildOverviewQueryParams(loader) {
  const params = new URLSearchParams();
  if (loader.place) {
    if (loader.place.location === null) {
      params.set("unplaced", "true");
    } else {
      params.set("location", loader.place.location);
      params.set("location_exact", "true");
    }
    params.set("favorite", loader.phase === "favorites" ? "true" : "false");
  }
  params.set("limit", String(OVERVIEW_BATCH_SIZE));
  params.set("offset", String(loader.offset));
  return params;
}

function clearOverviewPrefetchedImages() {
  for (const image of overviewPrefetchedImages.values()) image.src = "";
  overviewPrefetchedImages.clear();
}

function prefetchOverviewImages() {
  const needed = new Set();
  for (let offset = 1; offset <= OVERVIEW_PREFETCH_IMAGE_COUNT; offset += 1) {
    const photo = overviewSlidePhotos[overviewSlideIndex + offset];
    if (!photo) break;
    const url = photo.display_url || photo.thumb_url;
    if (url) needed.add(url);
  }
  for (const [url, image] of overviewPrefetchedImages) {
    if (needed.has(url)) continue;
    image.src = "";
    overviewPrefetchedImages.delete(url);
  }
  for (const url of needed) {
    if (overviewPrefetchedImages.has(url)) continue;
    const image = new Image();
    image.src = url;
    overviewPrefetchedImages.set(url, image);
  }
}

function showOverviewEmptyState(loader) {
  stopOverviewSlideshow();
  const image = $("overview-slide-image");
  image.classList.add("hidden");
  image.classList.remove("visible");
  const placeholder = $("overview-slide-placeholder");
  placeholder.textContent =
    loader.rawPhotoCount > 0 ? "这组照片还没有可预览的图片" : "暂时找不到这组照片";
  placeholder.classList.remove("hidden");
  $("overview-detail-note").textContent =
    loader.firstRawCaption || "这段回忆还没有写下碎碎念。";
  $("overview-slide-prev").classList.add("hidden");
  $("overview-slide-next").classList.add("hidden");
  $("overview-slide-dots").innerHTML = "";
  $("overview-slide-dots").classList.add("hidden");
  $("overview-slide-progress").classList.add("hidden");
}

function showOverviewLoadingPlaceholder() {
  stopOverviewSlideshow();
  const image = $("overview-slide-image");
  image.classList.add("hidden");
  image.classList.remove("visible");
  const placeholder = $("overview-slide-placeholder");
  placeholder.textContent = "加载中…";
  placeholder.classList.remove("hidden");
}

function selectOverviewTarget(place, options = {}) {
  const targetKey = place ? place.location : OVERVIEW_ALL_KEY;
  const previousPhotoId =
    options.preserveSlide && overviewLoadedComplete && overviewLoadedKey === targetKey
      ? overviewSlidePhotos[overviewSlideIndex]?.id || null
      : null;
  overviewLoadedKey = targetKey;
  overviewLoadedCover = place ? place.cover_thumb_url || "" : overviewAllSignature();
  overviewLoadedComplete = false;
  stopOverviewSlideshow();
  overviewDetailToken += 1;
  clearOverviewPrefetchedImages();
  overviewLoader = createOverviewLoader(place, previousPhotoId);
  overviewSlidePhotos = [];
  overviewSlideIndex = 0;
  overviewStepAfterLoad = 0;
  overviewSlideshowHovered = false;
  overviewSlideshowFocused = false;
  renderOverviewDetailShell(place);
  updateOverviewPinSelection();
  loadNextOverviewBatch();
}

async function loadNextOverviewBatch() {
  const loader = overviewLoader;
  if (!loader || loader.loading || (loader.exhausted && !loader.pendingPhotos.length)) return;
  const token = overviewDetailToken;
  const firstLoad = !overviewLoadedComplete;
  loader.loading = true;
  let added = 0;
  let failed = false;
  try {
    while (added < OVERVIEW_BATCH_SIZE && token === overviewDetailToken) {
      const pendingPhoto = loader.pendingPhotos.shift();
      if (pendingPhoto) {
        if (loader.seenIds.has(pendingPhoto.id)) continue;
        loader.seenIds.add(pendingPhoto.id);
        overviewSlidePhotos.push(pendingPhoto);
        if (loader.preservePhotoId === pendingPhoto.id) {
          overviewSlideIndex = overviewSlidePhotos.length - 1;
          loader.preservePhotoId = null;
        }
        added += 1;
        continue;
      }
      if (loader.exhausted) break;
      const params = buildOverviewQueryParams(loader);
      const batch = (await api(`/api/photos?${params.toString()}`)) || [];
      if (token !== overviewDetailToken || loader !== overviewLoader) return;
      if (loader.rawPhotoCount === 0 && batch.length > 0) {
        loader.firstRawCaption = batch[0].caption || "";
      }
      loader.rawPhotoCount += batch.length;
      loader.offset += batch.length;
      const rawComplete = batch.length < OVERVIEW_BATCH_SIZE;
      for (const photo of batch) {
        if (photo.display_url || photo.thumb_url) loader.pendingPhotos.push(photo);
      }
      if (rawComplete) {
        if (loader.phase === "favorites") {
          loader.phase = "regular";
          loader.offset = 0;
        } else {
          loader.exhausted = true;
        }
      }
    }
  } catch (err) {
    if (token !== overviewDetailToken || loader !== overviewLoader) return;
    failed = true;
    overviewStepAfterLoad = 0;
    if (!overviewSlidePhotos.length) {
      overviewLoadedComplete = false;
      stopOverviewSlideshow();
      $("overview-slide-image").classList.add("hidden");
      const placeholder = $("overview-slide-placeholder");
      placeholder.textContent = "照片预览加载失败";
      placeholder.classList.remove("hidden");
      $("overview-detail-note").textContent = err.message;
      $("overview-slide-prev").classList.add("hidden");
      $("overview-slide-next").classList.add("hidden");
      $("overview-slide-dots").classList.add("hidden");
      $("overview-slide-progress").classList.add("hidden");
    } else if ($("overview-slide-image").classList.contains("hidden")) {
      renderOverviewSlide();
    }
  } finally {
    if (loader === overviewLoader) loader.loading = false;
  }
  if (failed || token !== overviewDetailToken || loader !== overviewLoader) return;
  overviewLoadedComplete = true;
  loader.preservePhotoId = null;
  if (!overviewSlidePhotos.length) {
    showOverviewEmptyState(loader);
    return;
  }
  if (firstLoad) {
    renderOverviewSlide();
  } else if (overviewStepAfterLoad > 0) {
    const steps = overviewStepAfterLoad;
    overviewStepAfterLoad = 0;
    const lastIndex = overviewSlidePhotos.length - 1;
    if (overviewSlideIndex < lastIndex) {
      overviewSlideIndex = Math.min(overviewSlideIndex + steps, lastIndex);
    } else if (loader.exhausted && overviewSlidePhotos.length > 1) {
      overviewSlideIndex = (overviewSlideIndex + steps) % overviewSlidePhotos.length;
    }
    renderOverviewSlide();
  } else {
    updateOverviewSlideControls();
    prefetchOverviewImages();
  }
  if (!overviewSlideTimer) startOverviewSlideshow();
  maybePrefetchOverview();
}

function maybePrefetchOverview() {
  if (placesView !== "overview" || !overviewLoader) return;
  const remaining = overviewSlidePhotos.length - 1 - overviewSlideIndex;
  if (remaining <= OVERVIEW_PREFETCH_THRESHOLD) loadNextOverviewBatch();
}

function updateOverviewSlideControls() {
  const photo = overviewSlidePhotos[overviewSlideIndex];
  if (!photo) return;
  const total = overviewSlidePhotos.length;
  const multiple = total > 1;
  const canNavigate = multiple || Boolean(overviewLoader && !overviewLoader.exhausted);
  $("overview-slide-prev").classList.toggle("hidden", !canNavigate);
  $("overview-slide-next").classList.toggle("hidden", !canNavigate);
  const dots = $("overview-slide-dots");
  const progress = $("overview-slide-progress");
  const useDots = multiple && total <= OVERVIEW_DOT_LIMIT;
  dots.innerHTML = "";
  dots.classList.toggle("hidden", !useDots);
  progress.classList.toggle("hidden", !multiple || useDots);
  if (useDots) {
    overviewSlidePhotos.forEach((item, index) => {
      const dot = document.createElement("button");
      dot.type = "button";
      dot.className =
        index === overviewSlideIndex ? "overview-slide-dot active" : "overview-slide-dot";
      dot.setAttribute("aria-label", `第 ${index + 1} 张照片`);
      dot.setAttribute("aria-pressed", String(index === overviewSlideIndex));
      dot.addEventListener("click", () => {
        overviewSlideIndex = index;
        overviewStepAfterLoad = 0;
        renderOverviewSlide();
        startOverviewSlideshow();
      });
      dots.appendChild(dot);
    });
  } else if (multiple) {
    progress.textContent = `${overviewSlideIndex + 1} / ${total}`;
  }
  $("overview-detail-note").textContent = photo.caption || "这段回忆还没有写下碎碎念。";
}

function renderOverviewSlide() {
  const photo = overviewSlidePhotos[overviewSlideIndex];
  if (!photo) return;
  const source = photo.display_url || photo.thumb_url;
  const image = $("overview-slide-image");
  const placeholder = $("overview-slide-placeholder");
  placeholder.classList.add("hidden");
  image.classList.remove("hidden", "visible");
  image.alt = photo.caption || photo.location || `旅行照片 ${overviewSlideIndex + 1}`;
  image.onload = () => image.classList.add("visible");
  image.onerror = () => {
    image.classList.add("hidden");
    placeholder.textContent = "预览加载失败";
    placeholder.classList.remove("hidden");
  };
  image.src = source;
  if (image.complete && image.naturalWidth > 0) image.classList.add("visible");
  updateOverviewSlideControls();
  prefetchOverviewImages();
  maybePrefetchOverview();
}

function stepOverviewSlide(delta) {
  if (!overviewSlidePhotos.length) return;
  const target = overviewSlideIndex + delta;
  if (target >= overviewSlidePhotos.length) {
    if (overviewLoader && !overviewLoader.exhausted) {
      overviewStepAfterLoad += 1;
      showOverviewLoadingPlaceholder();
      loadNextOverviewBatch();
      return;
    }
    if (overviewSlidePhotos.length < 2) return;
    overviewSlideIndex = 0;
  } else if (target < 0) {
    if (overviewSlidePhotos.length < 2) return;
    overviewSlideIndex = overviewSlidePhotos.length - 1;
  } else {
    overviewSlideIndex = target;
  }
  overviewStepAfterLoad = 0;
  renderOverviewSlide();
  startOverviewSlideshow();
}

function stopOverviewSlideshow() {
  if (overviewSlideTimer) {
    clearInterval(overviewSlideTimer);
    overviewSlideTimer = null;
  }
}

function startOverviewSlideshow() {
  stopOverviewSlideshow();
  if (placesView !== "overview" || overviewSlidePhotos.length < 2) return;
  if (prefersReducedMotion() || overviewSlideshowHovered || overviewSlideshowFocused) return;
  overviewSlideTimer = setInterval(() => {
    if (overviewSlideIndex + 1 < overviewSlidePhotos.length) {
      overviewSlideIndex += 1;
      renderOverviewSlide();
      return;
    }
    if (overviewLoader && !overviewLoader.exhausted) {
      maybePrefetchOverview();
      return;
    }
    overviewSlideIndex = 0;
    renderOverviewSlide();
  }, OVERVIEW_SLIDE_INTERVAL_MS);
}

function viewOverviewPlacePhotos() {
  setPlacesView("cards");
  const target = $("photos-section");
  if (target) {
    target.scrollIntoView({
      block: "start",
      behavior: prefersReducedMotion() ? "auto" : "smooth",
    });
  }
}

function setOverviewMapState(state, message = "") {
  overviewMapState = state;
  const wrap = $("places-map-wrap");
  wrap.classList.remove("map-ready", "map-unavailable");
  const status = $("places-map-status");
  if (state === "ready") {
    wrap.classList.add("map-ready");
  } else if (state === "unavailable") {
    wrap.classList.add("map-unavailable");
    status.textContent = message || "地图暂不可用，可以先从地点列表浏览";
  } else if (state === "empty") {
    wrap.classList.add("map-unavailable");
    status.textContent = message || "还没有带坐标的足迹，可以先从地点列表浏览";
  } else {
    status.textContent = "地图加载中…";
  }
  updateOverviewFallbackList();
}

function updateOverviewFallbackList() {
  const block = $("overview-list-block");
  const named = namedPlaces();
  if (!named.length) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");
  $("overview-list-title").textContent = "全部足迹";
  const list = $("overview-location-list");
  list.innerHTML = "";

  const selectedKey = overviewSelectionKey();
  const allButton = document.createElement("button");
  allButton.type = "button";
  allButton.className = "overview-list-item overview-list-item-all";
  allButton.dataset.placeKey = OVERVIEW_ALL_KEY;
  const allActive = selectedKey === null;
  allButton.classList.toggle("active", allActive);
  allButton.setAttribute("aria-pressed", String(allActive));
  const allCover = document.createElement("span");
  allCover.className = "overview-list-cover";
  allCover.textContent = "全部";
  const allInfo = document.createElement("span");
  allInfo.className = "overview-list-info";
  const allName = document.createElement("span");
  allName.className = "overview-list-name";
  allName.textContent = "全部回忆";
  const allMeta = document.createElement("span");
  allMeta.className = "overview-list-meta";
  allMeta.textContent = [`${totalOverviewPhotos()} 张`, formatOverviewAllDates()]
    .filter(Boolean)
    .join(" · ");
  allInfo.append(allName, allMeta);
  allButton.append(allCover, allInfo);
  allButton.addEventListener("click", () => selectPlace(null, { scrollDetail: true }));
  list.appendChild(allButton);

  for (const place of named) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "overview-list-item";
    button.dataset.placeKey = place.location || "";
    const active = place.location === selectedKey;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
    const cover = document.createElement("span");
    cover.className = "overview-list-cover";
    if (place.cover_thumb_url) {
      const img = document.createElement("img");
      img.src = place.cover_thumb_url;
      img.alt = "";
      img.loading = "lazy";
      cover.appendChild(img);
    } else {
      cover.textContent = "足迹";
    }
    const info = document.createElement("span");
    info.className = "overview-list-info";
    const name = document.createElement("span");
    name.className = "overview-list-name";
    name.textContent = place.location || "未标记地点";
    const meta = document.createElement("span");
    meta.className = "overview-list-meta";
    meta.textContent = [
      place.geo ? null : "未定位",
      place.photo_count + " 张",
      formatPlaceDates(place),
    ]
      .filter(Boolean)
      .join(" · ");
    info.append(name, meta);
    button.append(cover, info);
    button.addEventListener("click", () => selectPlace(place, { scrollDetail: true }));
    list.appendChild(button);
  }
  updateOverviewPinSelection();
}

function clearOverviewMarkers() {
  for (const marker of overviewMarkers) marker.overlay.setMap(null);
  overviewMarkers = [];
}

function updateOverviewPinSelection() {
  const selectedKey = overviewSelectionKey();
  const hasSelection = selectedKey !== null;
  for (const marker of overviewMarkers) {
    const element = marker.overlay && marker.overlay.pinElement;
    if (!element) continue;
    const selected =
      hasSelection &&
      (marker.kind === "cluster"
        ? marker.places.some((place) => place.location === selectedKey)
        : marker.place.location === selectedKey);
    element.classList.toggle("selected", selected);
  }
  document.querySelectorAll(".overview-list-item").forEach((button) => {
    const active =
      button.dataset.placeKey === OVERVIEW_ALL_KEY
        ? selectedKey === null
        : button.dataset.placeKey === selectedKey;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });
}

function overviewPinSize(zoom) {
  const compact = window.matchMedia("(max-width: 640px)").matches ? 0.78 : 1;
  let width = 84;
  let height = 63;
  if (zoom <= 3) {
    width = 56;
    height = 42;
  } else if (zoom <= 5) {
    width = 64;
    height = 48;
  } else if (zoom <= 8) {
    width = 74;
    height = 55;
  }
  return { width: Math.round(width * compact), height: Math.round(height * compact) };
}

function overviewClusterSize(zoom) {
  const compact = window.matchMedia("(max-width: 640px)").matches ? 0.85 : 1;
  const base = zoom <= 3 ? 52 : zoom <= 5 ? 58 : 66;
  return Math.round(base * compact);
}

function overviewClusterThreshold(zoom) {
  const compact = window.matchMedia("(max-width: 640px)").matches ? 0.78 : 1;
  let base = 86;
  if (zoom <= 3) base = 82;
  else if (zoom <= 5) base = 86;
  else if (zoom <= 8) base = 78;
  else base = 72;
  return base * compact;
}

function projectGeoToWorldPixels(geo, zoom) {
  const scale = 256 * Math.pow(2, zoom);
  const siny = Math.min(Math.max(Math.sin((geo.latitude * Math.PI) / 180), -0.9999), 0.9999);
  return {
    x: ((geo.longitude + 180) / 360) * scale,
    y: (0.5 - Math.log((1 + siny) / (1 - siny)) / (4 * Math.PI)) * scale,
  };
}

function clusterPlacesForZoom(places, zoom) {
  const threshold = overviewClusterThreshold(zoom);
  const clusters = [];
  for (const place of places) {
    const point = projectGeoToWorldPixels(place.geo, zoom);
    let nearest = null;
    let nearestDistance = Infinity;
    for (const cluster of clusters) {
      const distance = Math.hypot(point.x - cluster.x, point.y - cluster.y);
      if (distance <= threshold && distance < nearestDistance) {
        nearest = cluster;
        nearestDistance = distance;
      }
    }
    if (!nearest) {
      clusters.push({ x: point.x, y: point.y, places: [place] });
      continue;
    }
    const count = nearest.places.length + 1;
    nearest.x = (nearest.x * nearest.places.length + point.x) / count;
    nearest.y = (nearest.y * nearest.places.length + point.y) / count;
    nearest.places.push(place);
  }
  return clusters.map((cluster) => cluster.places);
}

function renderOverviewMarkers(pins) {
  clearOverviewMarkers();
  if (!overviewMap) return;
  const zoom =
    typeof overviewMap.getZoom === "function" ? Number(overviewMap.getZoom()) : DEFAULT_MAP_ZOOM;
  overviewRenderedZoom = Math.round(zoom * 100) / 100;
  const clusters = clusterPlacesForZoom(pins, zoom);
  const pinSize = overviewPinSize(zoom);
  const clusterSize = overviewClusterSize(zoom);
  const order = new Map(pins.map((place, index) => [place.location, index]));
  for (const cluster of clusters) {
    if (cluster.length === 1) {
      const place = cluster[0];
      const overlay = createOverviewPin(place, pinSize, order.get(place.location) || 0);
      overviewMarkers.push({ kind: "place", place, overlay });
      continue;
    }
    const overlay = createOverviewCluster(cluster, clusterSize);
    overviewMarkers.push({ kind: "cluster", places: cluster, overlay });
  }
  updateOverviewPinSelection();
}

function handleOverviewMapIdle() {
  if (!overviewMap || !overviewMaps) return;
  const pins = namedPlaces().filter((place) => place.geo);
  if (!pins.length) return;
  const zoom = Math.round(overviewMap.getZoom() * 100) / 100;
  if (zoom === overviewRenderedZoom) return;
  renderOverviewMarkers(pins);
}

function ensureOverviewMap() {
  if (overviewMap) {
    if (overviewMaps && overviewMaps.event) overviewMaps.event.trigger(overviewMap, "resize");
    syncOverviewPins();
    return Promise.resolve();
  }
  if (overviewMapPromise) return overviewMapPromise;
  setOverviewMapState("loading");
  const loadPromise = (async () => {
    let maps;
    try {
      const apiKey = await ensureRuntimeConfig();
      maps = await loadGoogleMaps(apiKey);
    } catch {
      setOverviewMapState("unavailable");
      return;
    }
    if (placesView !== "overview" || $("places-overview").classList.contains("hidden")) return;
    try {
      const map = new maps.Map($("places-map"), {
        center: DEFAULT_MAP_CENTER,
        zoom: DEFAULT_MAP_ZOOM,
        styles: OVERVIEW_MAP_STYLES,
        mapTypeControl: false,
        streetViewControl: false,
        fullscreenControl: false,
        zoomControl: true,
      });
      overviewMaps = maps;
      overviewMap = map;
      map.addListener("idle", handleOverviewMapIdle);
      syncOverviewPins();
    } catch {
      setOverviewMapState("unavailable");
    }
  })();
  overviewMapPromise = loadPromise.finally(() => {
    overviewMapPromise = null;
  });
  return overviewMapPromise;
}

function syncOverviewPins() {
  clearOverviewMarkers();
  if (!overviewMap || !overviewMaps) return;
  const pins = namedPlaces().filter((place) => place.geo);
  if (!pins.length) {
    overviewRenderedZoom = null;
    setOverviewMapState("empty");
    return;
  }
  setOverviewMapState("ready");
  renderOverviewMarkers(pins);
  const bounds = new overviewMaps.LatLngBounds();
  for (const place of pins) {
    bounds.extend({ lat: place.geo.latitude, lng: place.geo.longitude });
  }
  if (pins.length === 1) {
    const only = pins[0].geo;
    overviewMap.setCenter({ lat: only.latitude, lng: only.longitude });
    overviewMap.setZoom(11);
  } else {
    overviewMap.fitBounds(bounds, 56);
  }
  updateOverviewPinSelection();
}

function zoomToOverviewCluster(places) {
  if (!overviewMap || !overviewMaps) return;
  const distinct = new Set(
    places.map((place) => `${place.geo.latitude},${place.geo.longitude}`),
  );
  if (distinct.size === 1) {
    selectPlace(places[0], { scrollDetail: true });
    return;
  }
  const bounds = new overviewMaps.LatLngBounds();
  for (const place of places) {
    bounds.extend({ lat: place.geo.latitude, lng: place.geo.longitude });
  }
  overviewMap.fitBounds(bounds, 80);
}

function createOverviewPin(place, size, index) {
  const maps = overviewMaps;
  const map = overviewMap;
  class PlacePinOverlay extends maps.OverlayView {
    constructor() {
      super();
      this.pinElement = null;
      this.setMap(map);
    }

    onAdd() {
      const element = document.createElement("div");
      element.className = "overview-pin";
      element.style.setProperty("--pin-w", `${size.width}px`);
      element.style.setProperty("--pin-h", `${size.height}px`);
      if (place.photo_count > 1) element.classList.add("stacked");
      if (index % 2 === 1) element.classList.add("tape-sky");
      const button = document.createElement("button");
      button.type = "button";
      button.className = "overview-pin-button";
      button.setAttribute("aria-label", `查看 ${place.location}`);
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        selectPlace(place, { scrollDetail: true });
      });
      const photo = document.createElement("span");
      photo.className = "overview-pin-photo";
      if (place.cover_thumb_url) {
        const img = document.createElement("img");
        img.src = place.cover_thumb_url;
        img.alt = "";
        img.loading = "lazy";
        photo.appendChild(img);
      } else {
        photo.classList.add("empty");
        photo.textContent = "足迹";
      }
      const count = document.createElement("span");
      count.className = "overview-pin-count";
      count.textContent = String(place.photo_count);
      const label = document.createElement("span");
      label.className = "overview-pin-label";
      label.textContent = place.location || "";
      const dot = document.createElement("span");
      dot.className = "overview-pin-dot";
      button.append(photo, count, label, dot);
      element.appendChild(button);
      this.pinElement = element;
      this.getPanes().overlayMouseTarget.appendChild(element);
    }

    draw() {
      if (!this.pinElement) return;
      const projection = this.getProjection();
      if (!projection) return;
      const point = projection.fromLatLngToDivPixel(
        new maps.LatLng(place.geo.latitude, place.geo.longitude),
      );
      if (!point) return;
      this.pinElement.style.left = `${point.x}px`;
      this.pinElement.style.top = `${point.y}px`;
    }

    onRemove() {
      if (this.pinElement) {
        this.pinElement.remove();
        this.pinElement = null;
      }
    }
  }
  return new PlacePinOverlay();
}

function createOverviewCluster(places, size) {
  const maps = overviewMaps;
  const map = overviewMap;
  const center = {
    latitude: places.reduce((sum, place) => sum + place.geo.latitude, 0) / places.length,
    longitude: places.reduce((sum, place) => sum + place.geo.longitude, 0) / places.length,
  };
  class ClusterOverlay extends maps.OverlayView {
    constructor() {
      super();
      this.pinElement = null;
      this.setMap(map);
    }

    onAdd() {
      const element = document.createElement("div");
      element.className = "overview-cluster";
      element.style.setProperty("--cluster-size", `${size}px`);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "overview-cluster-button";
      button.setAttribute("aria-label", `放大查看 ${places.length} 个足迹`);
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        zoomToOverviewCluster(places);
      });
      const stack = document.createElement("span");
      stack.className = "overview-cluster-stack";
      const covers = places.filter((place) => place.cover_thumb_url).slice(0, 3);
      if (covers.length) {
        for (const place of covers) {
          const img = document.createElement("img");
          img.src = place.cover_thumb_url;
          img.alt = "";
          img.loading = "lazy";
          stack.appendChild(img);
        }
      } else {
        const placeholder = document.createElement("span");
        placeholder.className = "overview-cluster-placeholder";
        placeholder.textContent = "足迹";
        stack.appendChild(placeholder);
      }
      const count = document.createElement("span");
      count.className = "overview-cluster-count";
      count.textContent = String(places.length);
      stack.appendChild(count);
      const label = document.createElement("span");
      label.className = "overview-cluster-label";
      label.textContent = `${places.length} 个足迹`;
      button.append(stack, label);
      element.appendChild(button);
      this.pinElement = element;
      this.getPanes().overlayMouseTarget.appendChild(element);
    }

    draw() {
      if (!this.pinElement) return;
      const projection = this.getProjection();
      if (!projection) return;
      const point = projection.fromLatLngToDivPixel(
        new maps.LatLng(center.latitude, center.longitude),
      );
      if (!point) return;
      this.pinElement.style.left = `${point.x}px`;
      this.pinElement.style.top = `${point.y}px`;
    }

    onRemove() {
      if (this.pinElement) {
        this.pinElement.remove();
        this.pinElement = null;
      }
    }
  }
  return new ClusterOverlay();
}

function schedulePhotoPoll() {
  if (placesView !== "cards" || pollTimer) return;
  if (!currentPhotos.some((photo) => ["pending", "processing"].includes(photo.processing_status))) {
    return;
  }
  pollTimer = setTimeout(() => {
    pollTimer = null;
    if (placesView !== "cards") return;
    loadPlaces();
    loadPhotos(currentPage, true);
  }, 3000);
}

function parseTotalPhotoCount(response) {
  const raw = response.headers.get("X-Total-Count");
  if (raw === null || raw.trim() === "") return null;
  const value = Number(raw);
  return Number.isFinite(value) && value >= 0 ? Math.floor(value) : null;
}

async function loadPhotos(page = 0, preserveSelection = false) {
  const selectionKey = activePhotoKey();
  const token = ++photosLoadToken;
  const params = new URLSearchParams();
  if (activePlace) {
    if (activePlace.location === null) params.set("unplaced", "true");
    else params.set("location", activePlace.location);
  }
  if (hiddenViewActive) params.set("hidden", "true");
  params.set("limit", String(pageSize));
  params.set("offset", String(page * pageSize));

  clearPoll();
  if (!preserveSelection) selectedIds.clear();
  setAppError("");
  try {
    const { data, response } = await requestApi(`/api/photos?${params.toString()}`);
    if (token !== photosLoadToken || selectionKey !== activePhotoKey()) return [];
    const photos = data || [];
    const total = parseTotalPhotoCount(response);
    if (total !== null && page > 0 && photos.length === 0 && total > 0) {
      const lastPage = Math.max(0, Math.ceil(total / pageSize) - 1);
      if (lastPage !== page) return loadPhotos(lastPage, preserveSelection);
    }
    currentPage = page;
    currentPhotos = photos;
    totalPhotoCount = total;
    hasNextPage = total !== null ? (page + 1) * pageSize < total : photos.length === pageSize;
    photosLoadedKey = selectionKey;
    for (const id of Array.from(selectedIds)) {
      if (!photos.some((photo) => photo.id === id)) selectedIds.delete(id);
    }
    renderPhotos(photos);
    renderPagination();
    updateSelectionBar();
    schedulePhotoPoll();
    return photos;
  } catch (err) {
    if (token !== photosLoadToken || selectionKey !== activePhotoKey()) return [];
    setAppError(err.message);
    return [];
  }
}

function buildPageItems(current, total) {
  if (total <= 7) return Array.from({ length: total }, (_, index) => index + 1);
  const pages = new Set([1, total, current - 1, current, current + 1]);
  if (current <= 3) {
    for (let page = 2; page <= 4; page += 1) pages.add(page);
  }
  if (current >= total - 2) {
    for (let page = total - 3; page < total; page += 1) pages.add(page);
  }
  const sorted = [...pages].filter((page) => page >= 1 && page <= total).sort((a, b) => a - b);
  const items = [];
  for (let i = 0; i < sorted.length; i += 1) {
    if (i > 0 && sorted[i] - sorted[i - 1] > 1) items.push("ellipsis");
    items.push(sorted[i]);
  }
  return items;
}

function renderPagination() {
  const pagination = $("pagination");
  const hasPhotos =
    totalPhotoCount !== null
      ? totalPhotoCount > 0
      : currentPhotos.length > 0 || currentPage > 0 || hasNextPage;
  pagination.classList.toggle("hidden", !hasPhotos);
  const sizeSelect = $("page-size");
  if (sizeSelect.value !== String(pageSize)) sizeSelect.value = String(pageSize);
  const numbers = $("page-numbers");
  numbers.innerHTML = "";
  if (!hasPhotos) {
    numbers.classList.add("hidden");
    return;
  }
  const totalPages =
    totalPhotoCount !== null ? Math.max(1, Math.ceil(totalPhotoCount / pageSize)) : null;
  $("page-info").textContent =
    totalPages !== null ? `第 ${currentPage + 1} / ${totalPages} 页` : `第 ${currentPage + 1} 页`;
  $("prev-page").disabled = currentPage === 0;
  $("next-page").disabled = totalPages !== null ? currentPage >= totalPages - 1 : !hasNextPage;
  if (totalPages === null || totalPages <= 1) {
    numbers.classList.add("hidden");
    return;
  }
  numbers.classList.remove("hidden");
  for (const item of buildPageItems(currentPage + 1, totalPages)) {
    if (item === "ellipsis") {
      const ellipsis = document.createElement("span");
      ellipsis.className = "page-ellipsis";
      ellipsis.textContent = "…";
      ellipsis.setAttribute("aria-hidden", "true");
      numbers.appendChild(ellipsis);
      continue;
    }
    const button = document.createElement("button");
    button.type = "button";
    button.className = "page-number";
    button.textContent = String(item);
    button.setAttribute("aria-label", `第 ${item} 页`);
    if (item === currentPage + 1) {
      button.classList.add("active");
      button.setAttribute("aria-current", "page");
    } else {
      button.addEventListener("click", () => loadPhotos(item - 1));
    }
    numbers.appendChild(button);
  }
}

function renderPhotos(photos) {
  const grid = $("photo-grid");
  grid.innerHTML = "";
  if (photos.length === 0) {
    grid.innerHTML = hiddenViewActive
      ? '<p class="empty">还没有隐藏的照片</p>'
      : '<p class="empty">还没有照片，记录第一段旅行回忆吧 💕</p>';
    return;
  }
  for (const photo of photos) {
    const card = document.createElement("figure");
    card.className = photo.hidden ? "photo-card hidden-photo" : "photo-card";
    card.dataset.photoId = photo.id;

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
    editButton.textContent = "编辑信息";
    editButton.setAttribute("aria-label", `编辑 ${photo.filename} 的信息`);
    editButton.addEventListener("click", () => {
      const current = getCurrentPhoto(photo.id) || photo;
      openLocationEditor([current]);
    });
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
      img.className = "photo-media-image";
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
        openButton.addEventListener("click", () => {
          const current = getCurrentPhoto(photo.id) || photo;
          openLightbox(current);
        });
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
    const mood = getPhotoMood(photo);
    if (mood) {
      const moodRow = document.createElement("div");
      moodRow.className = "photo-mood-row";
      renderPhotoMoodRow(moodRow, mood);
      caption.appendChild(moodRow);
    }
    const metaRow = document.createElement("div");
    metaRow.className = "photo-meta-row";
    const date = formatPhotoDate(photo.created_at);
    if (date) {
      const meta = document.createElement("span");
      meta.className = "photo-meta";
      meta.textContent = date;
      metaRow.appendChild(meta);
    }
    const favoriteButton = document.createElement("button");
    favoriteButton.type = "button";
    favoriteButton.className = photo.favorite ? "favorite-toggle active" : "favorite-toggle";
    favoriteButton.innerHTML = heartIcon(Boolean(photo.favorite));
    favoriteButton.setAttribute("aria-pressed", String(Boolean(photo.favorite)));
    favoriteButton.setAttribute(
      "aria-label",
      photo.favorite ? `取消收藏 ${photo.filename}` : `收藏 ${photo.filename}`,
    );
    favoriteButton.addEventListener("click", (event) => {
      event.stopPropagation();
      const current = getCurrentPhoto(photo.id) || photo;
      setPhotoFavorite(photo.id, !current.favorite);
    });
    const hideButton = document.createElement("button");
    hideButton.type = "button";
    hideButton.className = "hide-toggle";
    updateHideButton(hideButton, photo);
    hideButton.addEventListener("click", (event) => {
      event.stopPropagation();
      const current = getCurrentPhoto(photo.id) || photo;
      setPhotoHidden(photo.id, !current.hidden);
    });
    const metaActions = document.createElement("div");
    metaActions.className = "photo-meta-actions";
    metaActions.append(favoriteButton, hideButton);
    metaRow.appendChild(metaActions);
    caption.appendChild(metaRow);
    card.appendChild(caption);
    grid.appendChild(card);
  }
}

function getCurrentPhoto(photoId) {
  if (lightboxPhoto && lightboxPhoto.id === photoId) return lightboxPhoto;
  return (
    currentPhotos.find((photo) => photo.id === photoId) ||
    lightboxPhotos.find((photo) => photo.id === photoId) ||
    null
  );
}

function updateFavoriteButton(button, photo, isLightbox = false) {
  const favorite = Boolean(photo.favorite);
  button.classList.toggle("active", favorite);
  button.innerHTML = isLightbox
    ? `${heartIcon(favorite)}<span>${favorite ? "已收藏" : "收藏"}</span>`
    : heartIcon(favorite);
  button.setAttribute("aria-pressed", String(favorite));
  const label = isLightbox
    ? favorite
      ? "取消收藏当前照片"
      : "收藏当前照片"
    : favorite
      ? `取消收藏 ${photo.filename}`
      : `收藏 ${photo.filename}`;
  button.setAttribute("aria-label", label);
}

function updateLightboxDetails(photo) {
  $("lightbox-image").alt = photo.caption || photo.location || photo.filename;
  $("lightbox-title").textContent = photo.location || photo.caption || photo.filename;
  const details = [];
  const date = formatPhotoDate(photo.created_at);
  if (date) details.push(date);
  if (photo.location && photo.caption) details.push(photo.caption);
  if (!details.length) details.push(photo.filename);
  $("lightbox-caption").textContent = details.join(" · ");
  updateFavoriteButton($("lightbox-favorite"), photo, true);
  updateHideButton($("lightbox-hide"), photo, true);
}

function updateHideButton(button, photo, isLightbox = false) {
  if (!button) return;
  const hidden = Boolean(photo.hidden);
  button.classList.toggle("active", hidden);
  button.textContent = hidden ? (isLightbox ? "取消隐藏" : "显示") : "隐藏";
  button.setAttribute("aria-pressed", String(hidden));
  button.setAttribute(
    "aria-label",
    hidden ? `取消隐藏 ${photo.filename}` : `隐藏 ${photo.filename}`,
  );
}

function updatePhotoCard(photo) {
  const card = document.querySelector(`.photo-card[data-photo-id="${photo.id}"]`);
  if (!card) return;
  const caption = card.querySelector(".photo-caption");
  const title = card.querySelector(".photo-title");
  if (title) title.textContent = photo.location || photo.caption || photo.filename;
  if (caption) {
    let note = caption.querySelector(".photo-note");
    const noteText = photo.location && photo.caption ? photo.caption : "";
    if (noteText) {
      if (!note && title) {
        note = document.createElement("span");
        note.className = "photo-note";
        title.insertAdjacentElement("afterend", note);
      }
      if (note) note.textContent = noteText;
    } else if (note) {
      note.remove();
    }
    const mood = getPhotoMood(photo);
    let moodRow = caption.querySelector(".photo-mood-row");
    if (mood) {
      if (!moodRow) {
        moodRow = document.createElement("div");
        moodRow.className = "photo-mood-row";
        const anchor = caption.querySelector(".photo-note") || title;
        if (anchor) anchor.insertAdjacentElement("afterend", moodRow);
        else caption.prepend(moodRow);
      }
      renderPhotoMoodRow(moodRow, mood);
    } else if (moodRow) {
      moodRow.remove();
    }
  }
  const favoriteButton = card.querySelector(".favorite-toggle");
  if (favoriteButton) updateFavoriteButton(favoriteButton, photo);
  card.classList.toggle("hidden-photo", Boolean(photo.hidden));
  const hideButton = card.querySelector(".hide-toggle");
  if (hideButton) updateHideButton(hideButton, photo);
  const image = card.querySelector(".photo-media-image");
  if (image) image.alt = photo.caption || photo.location || photo.filename;
  const openButton = card.querySelector(".photo-open");
  if (openButton) {
    openButton.setAttribute(
      "aria-label",
      `查看 ${photo.location || photo.caption || photo.filename}`,
    );
  }
}

function applyPhotoUpdateLocally(updated) {
  currentPhotos = currentPhotos.map((photo) => (photo.id === updated.id ? updated : photo));
  lightboxPhotos = lightboxPhotos.map((photo) => (photo.id === updated.id ? updated : photo));
  if (lightboxPhoto && lightboxPhoto.id === updated.id) {
    lightboxPhoto = updated;
    updateLightboxDetails(updated);
  }
  updatePhotoCard(updated);
  updateSelectionBar();
}

async function setPhotoFavorite(photoId, favorite) {
  if (pendingFavoriteIds.has(photoId)) return;
  const photo = getCurrentPhoto(photoId);
  if (!photo) return;
  const previous = photo;
  pendingFavoriteIds.add(photoId);
  setAppError("");
  applyPhotoUpdateLocally({ ...photo, favorite });
  try {
    const updated = await api(`/api/photos/${photoId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ favorite }),
    });
    applyPhotoUpdateLocally(updated);
    schedulePlacesRefresh();
    showToast(favorite ? "已收藏" : "已取消收藏");
  } catch (err) {
    applyPhotoUpdateLocally(previous);
    showToast(err.message, "error");
  } finally {
    pendingFavoriteIds.delete(photoId);
  }
}

async function setSelectedFavorite(favorite) {
  if (selectedFavoritePending) return;
  const ids = Array.from(selectedIds);
  if (!ids.length) return;
  const previousPhotos = ids
    .map((id) => getCurrentPhoto(id))
    .filter((photo) => photo !== null);
  if (!previousPhotos.length) return;
  selectedFavoritePending = true;
  setAppError("");
  for (const photo of previousPhotos) {
    applyPhotoUpdateLocally({ ...photo, favorite });
  }
  try {
    await api("/api/photos/batch", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, favorite }),
    });
    schedulePlacesRefresh();
    showToast(favorite ? `已收藏 ${ids.length} 张照片` : `已取消收藏 ${ids.length} 张照片`);
  } catch (err) {
    for (const photo of previousPhotos) applyPhotoUpdateLocally(photo);
    showToast(err.message, "error");
  } finally {
    selectedFavoritePending = false;
  }
}

async function setPhotoHidden(photoId, hidden) {
  const photo = getCurrentPhoto(photoId);
  if (!photo) return;
  setAppError("");
  try {
    const updated = await api(`/api/photos/${photoId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ hidden }),
    });
    applyPhotoUpdateLocally(updated);
    if (lightboxPhoto && lightboxPhoto.id === photoId) closeLightbox();
    showToast(hidden ? "照片已隐藏" : "已取消隐藏");
    const targetPage = currentPage > 0 && currentPhotos.length <= 1 ? currentPage - 1 : currentPage;
    await Promise.all([loadPhotos(targetPage), loadPlaces()]);
  } catch (err) {
    setAppError(err.message);
    showToast(err.message, "error");
  }
}

async function setSelectedHidden(hidden) {
  const ids = Array.from(selectedIds);
  if (!ids.length) return;
  setAppError("");
  try {
    await api("/api/photos/batch", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, hidden }),
    });
    selectedIds.clear();
    showToast(hidden ? `已隐藏 ${ids.length} 张照片` : `已取消隐藏 ${ids.length} 张照片`);
    const targetPage =
      currentPage > 0 && currentPhotos.length <= ids.length ? currentPage - 1 : currentPage;
    await Promise.all([loadPhotos(targetPage), loadPlaces()]);
  } catch (err) {
    setAppError(err.message);
    showToast(err.message, "error");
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
  $("lightbox-image").src = photo.display_url || "";
  updateLightboxDetails(photo);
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
  const selectedPhotos = currentPhotos.filter((photo) => selectedIds.has(photo.id));
  const allFavorite =
    selectedPhotos.length > 0 && selectedPhotos.every((photo) => Boolean(photo.favorite));
  $("selected-count").textContent = `已选 ${count} 张`;
  $("edit-location-selected").textContent = count > 1 ? "批量编辑" : "编辑信息";
  $("favorite-selected").textContent = allFavorite ? "取消收藏" : "收藏所选";
  const allHidden =
    selectedPhotos.length > 0
      ? selectedPhotos.every((photo) => Boolean(photo.hidden))
      : hiddenViewActive;
  $("hide-selected").textContent = allHidden ? "取消隐藏" : "隐藏所选";
  $("edit-location-selected").disabled = count === 0;
  $("favorite-selected").disabled = count === 0;
  $("hide-selected").disabled = count === 0;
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

function clearLocationSearchTimer() {
  if (locationEditor.searchTimer) {
    clearTimeout(locationEditor.searchTimer);
    locationEditor.searchTimer = null;
  }
}

function hideSearchResults() {
  clearLocationSearchTimer();
  locationEditor.searchToken += 1;
  const results = $("location-search-results");
  results.classList.add("hidden");
  results.innerHTML = "";
}

function renderLocationSearchState(message, kind = "") {
  const results = $("location-search-results");
  results.innerHTML = "";
  const status = document.createElement("p");
  status.className = kind ? `search-result-state ${kind}` : "search-result-state";
  status.textContent = message;
  results.appendChild(status);
  results.classList.remove("hidden");
}

function renderLocationSearchResults(candidates) {
  if (!candidates.length) {
    renderLocationSearchState("未找到匹配地点，试试输入更完整的地址，或直接在地图上选点。");
    return;
  }
  const results = $("location-search-results");
  results.innerHTML = "";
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
  clearLocationSearchTimer();
  const query = $("location-search-input").value.trim();
  if (!query) {
    hideSearchResults();
    return;
  }
  const token = ++locationEditor.searchToken;
  $("location-modal-error").textContent = "";
  renderLocationSearchState("正在搜索地点…", "loading");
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
    renderLocationSearchState(`地点搜索失败：${err.message}`, "error");
  }
}

function scheduleLocationSearch() {
  clearLocationSearchTimer();
  locationEditor.searchToken += 1;
  const query = $("location-search-input").value.trim();
  if (query.length < LOCATION_SEARCH_MIN_CHARS) {
    hideSearchResults();
    return;
  }
  locationEditor.searchTimer = setTimeout(() => {
    locationEditor.searchTimer = null;
    performLocationSearch();
  }, LOCATION_SEARCH_DEBOUNCE_MS);
}

function getBatchFieldMode(field) {
  const checked = document.querySelector(`input[name="batch-${field}-mode"]:checked`);
  return checked ? checked.value : "unchanged";
}

function setBatchFieldMode(field, mode) {
  document.querySelectorAll(`input[name="batch-${field}-mode"]`).forEach((input) => {
    input.checked = input.value === mode;
  });
}

function updateLocationEditorBatchState() {
  const multi = locationEditor.ids.length > 1;
  if (!multi) {
    $("photo-edit-caption").disabled = false;
    editMoodPicker?.setDisabled(false);
    $("location-field-block")?.classList.remove("batch-disabled");
    for (const id of [
      "location-search-input",
      "location-search-btn",
      "location-edit-text",
      "location-edit-lat",
      "location-edit-lng",
      "location-clear-btn",
    ]) {
      $(id).disabled = false;
    }
    return;
  }
  const captionMode = getBatchFieldMode("caption");
  const moodMode = getBatchFieldMode("mood");
  const locationMode = getBatchFieldMode("location");
  $("photo-edit-caption").disabled = captionMode !== "set";
  editMoodPicker?.setDisabled(moodMode !== "set");
  const locationEnabled = locationMode === "set";
  $("location-field-block")?.classList.toggle("batch-disabled", !locationEnabled);
  for (const id of [
    "location-search-input",
    "location-search-btn",
    "location-edit-text",
    "location-edit-lat",
    "location-edit-lng",
    "location-clear-btn",
  ]) {
    $(id).disabled = !locationEnabled;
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
  locationEditor.reverseToken += 1;

  const single = photos.length === 1;
  $("photo-edit-fields").classList.remove("hidden");
  for (const modeId of ["batch-caption-mode", "batch-mood-mode", "batch-location-mode"]) {
    $(modeId).classList.toggle("hidden", single);
  }
  setBatchFieldMode("caption", "unchanged");
  setBatchFieldMode("mood", "unchanged");
  setBatchFieldMode("location", "unchanged");
  $("photo-edit-caption").value = single ? first.caption || "" : "";
  if (single) editMoodPicker?.setFromTags(first.tags || []);
  else editMoodPicker?.clear();
  $("location-edit-text").value = allSameLocation ? first.location || "" : "";
  $("location-edit-lat").value = initialGeo ? formatCoord(initialGeo.latitude) : "";
  $("location-edit-lng").value = initialGeo ? formatCoord(initialGeo.longitude) : "";
  $("location-search-input").value = "";
  hideSearchResults();
  $("location-modal-title").textContent = single
    ? "编辑信息"
    : `批量编辑（${photos.length} 张）`;
  $("location-modal-hint").textContent = single
    ? ""
    : "默认不修改字段；选择“设置”或“清空”后才会覆盖所选照片。";
  $("location-modal-error").textContent = "";
  $("location-save-btn").disabled = false;
  updateLocationEditorBatchState();
  $("location-modal").classList.remove("hidden");
  document.body.classList.add("modal-open");

  const session = ++locationEditor.session;
  setupLocationEditorMap(session);
}

function closeLocationModal() {
  $("location-modal").classList.add("hidden");
  locationEditor.session += 1;
  locationEditor.reverseToken += 1;
  locationEditor.ids = [];
  $("location-save-btn").disabled = false;
  $("location-modal-error").textContent = "";
  hideSearchResults();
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

function createMoodPicker(containerId) {
  const container = $(containerId);
  let selectedPreset = null;
  let customSelected = false;
  let customValue = "";
  let baseline = "";
  let disabled = false;

  const summary = document.createElement("p");
  summary.className = "mood-summary hidden";
  const grid = document.createElement("div");
  grid.className = "mood-grid";
  grid.setAttribute("role", "group");
  grid.setAttribute("aria-label", "心情");
  const buttons = new Map();

  function currentValue() {
    if (selectedPreset) return selectedPreset;
    if (customSelected) {
      const trimmed = customValue.trim();
      return trimmed || null;
    }
    return null;
  }

  function updateUI() {
    const activeKey = customSelected ? "__custom__" : selectedPreset || "";
    for (const [key, button] of buttons) {
      const selected = key === activeKey;
      button.classList.toggle("selected", selected);
      button.setAttribute("aria-pressed", String(selected));
      button.disabled = disabled;
    }
    customRow.classList.toggle("hidden", !customSelected);
    if (customInput.value !== customValue) customInput.value = customValue;
    customInput.disabled = disabled;
    const value = currentValue();
    summary.textContent = value ? `已选：${value}` : "";
    summary.classList.toggle("hidden", !value);
  }

  function selectPreset(name) {
    if (disabled) return;
    if (selectedPreset === name && !customSelected) {
      selectedPreset = null;
    } else {
      selectedPreset = name;
      customSelected = false;
    }
    updateUI();
  }

  function selectCustom() {
    if (disabled) return;
    selectedPreset = null;
    customSelected = true;
    updateUI();
    customInput.focus();
  }

  for (const preset of MOOD_PRESETS) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "mood-option";
    button.dataset.mood = preset.name;
    const image = document.createElement("img");
    image.src = preset.icon;
    image.alt = "";
    const label = document.createElement("span");
    label.textContent = preset.name;
    button.append(image, label);
    button.addEventListener("click", () => selectPreset(preset.name));
    buttons.set(preset.name, button);
    grid.appendChild(button);
  }

  const customButton = document.createElement("button");
  customButton.type = "button";
  customButton.className = "mood-option";
  customButton.dataset.mood = "__custom__";
  const customImage = document.createElement("img");
  customImage.src = MOOD_CUSTOM_ICON;
  customImage.alt = "";
  const customLabel = document.createElement("span");
  customLabel.textContent = "自定义";
  customButton.append(customImage, customLabel);
  customButton.addEventListener("click", selectCustom);
  buttons.set("__custom__", customButton);
  grid.appendChild(customButton);

  const customRow = document.createElement("div");
  customRow.className = "mood-custom-row hidden";
  const customInput = document.createElement("input");
  customInput.type = "text";
  customInput.maxLength = 30;
  customInput.placeholder = "写下现在的心情";
  customInput.setAttribute("aria-label", "自定义心情");
  customInput.addEventListener("input", () => {
    if (!customSelected) return;
    customValue = customInput.value;
    updateUI();
  });
  customRow.appendChild(customInput);
  container.append(summary, grid, customRow);
  updateUI();

  return {
    getValue() {
      return currentValue();
    },
    hasChanged() {
      return (currentValue() || "") !== baseline;
    },
    setFromTags(tags) {
      const list = Array.isArray(tags) ? tags.filter(Boolean) : [];
      selectedPreset = null;
      customSelected = false;
      customValue = "";
      const first = list[0] || "";
      if (first) {
        if (MOOD_PRESETS.some((preset) => preset.name === first)) selectedPreset = first;
        else {
          customSelected = true;
          customValue = first;
        }
      }
      baseline = currentValue() || "";
      updateUI();
    },
    clear() {
      selectedPreset = null;
      customSelected = false;
      customValue = "";
      baseline = "";
      updateUI();
    },
    setDisabled(value) {
      disabled = Boolean(value);
      updateUI();
    },
  };
}

function readLocationEditorPayload(requireValue = false) {
  $("location-modal-error").textContent = "";
  const locationText = $("location-edit-text").value.trim();
  const latText = $("location-edit-lat").value.trim();
  const lngText = $("location-edit-lng").value.trim();

  let geo = null;
  if (latText || lngText) {
    if (!latText || !lngText) {
      $("location-modal-error").textContent = "请同时填写纬度和经度";
      return null;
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
      return null;
    }
    geo = { latitude, longitude };
  }

  const hasLocation = locationText.length > 0;
  if (requireValue && !hasLocation && !geo) {
    $("location-modal-error").textContent = "请填写地点或经纬度，或选择“清空”";
    return null;
  }
  const source = hasLocation || geo ? (locationEditor.source === "map" ? "map" : "manual") : null;
  return {
    location: hasLocation ? locationText : null,
    geo,
    source,
  };
}

function rollbackPhotos(previousPhotos) {
  for (const photo of previousPhotos) applyPhotoUpdateLocally(photo);
}

async function saveLocationEditor() {
  $("location-modal-error").textContent = "";
  const ids = [...locationEditor.ids];
  const single = ids.length === 1;
  const previousPhotos = ids
    .map((id) => getCurrentPhoto(id))
    .filter((photo) => photo !== null);

  if (single) {
    const payload = readLocationEditorPayload(false);
    if (!payload) return;
    const caption = $("photo-edit-caption").value.trim();
    const moodChanged = Boolean(editMoodPicker?.hasChanged());
    const mood = editMoodPicker ? editMoodPicker.getValue() : null;
    const tags = moodChanged ? (mood ? [mood] : []) : null;
    const optimisticUpdates = previousPhotos.map((photo) => ({
      ...photo,
      location: payload.location,
      geo: payload.geo,
      location_source: payload.source,
      caption,
      ...(moodChanged ? { tags: tags || [] } : {}),
    }));
    for (const updated of optimisticUpdates) applyPhotoUpdateLocally(updated);
    closeLightbox();
    closeLocationModal();
    setAppError("");
    try {
      const body = { ...payload, caption };
      if (moodChanged) body.tags = tags || [];
      const updated = await api(`/api/photos/${ids[0]}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      applyPhotoUpdateLocally(updated);
      schedulePlacesRefresh();
      showToast("信息已更新");
    } catch (err) {
      rollbackPhotos(previousPhotos);
      showToast(err.message, "error");
    }
    return;
  }

  const captionMode = getBatchFieldMode("caption");
  const moodMode = getBatchFieldMode("mood");
  const locationMode = getBatchFieldMode("location");
  const request = {};
  const optimistic = {};

  if (captionMode === "clear") {
    request.caption = "";
    optimistic.caption = "";
  } else if (captionMode === "set") {
    const caption = $("photo-edit-caption").value.trim();
    request.caption = caption;
    optimistic.caption = caption;
  }

  if (moodMode === "clear") {
    request.tags = [];
    optimistic.tags = [];
  } else if (moodMode === "set") {
    const mood = editMoodPicker ? editMoodPicker.getValue() : null;
    const tags = mood ? [mood] : [];
    request.tags = tags;
    optimistic.tags = tags;
  }

  if (locationMode === "clear") {
    request.location = null;
    request.geo = null;
    request.source = null;
    optimistic.location = null;
    optimistic.geo = null;
    optimistic.location_source = null;
  } else if (locationMode === "set") {
    const payload = readLocationEditorPayload(true);
    if (!payload) return;
    Object.assign(request, payload);
    optimistic.location = payload.location;
    optimistic.geo = payload.geo;
    optimistic.location_source = payload.source;
  }

  if (!Object.keys(request).length) {
    $("location-modal-error").textContent = "请至少选择一个要修改的字段";
    return;
  }

  for (const photo of previousPhotos) {
    applyPhotoUpdateLocally({ ...photo, ...optimistic });
  }
  closeLightbox();
  closeLocationModal();
  setAppError("");
  try {
    const data = await api("/api/photos/batch", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, ...request }),
    });
    const updatedIds = Array.isArray(data?.updated) ? data.updated : [];
    const missingIds = Array.isArray(data?.missing) ? data.missing : [];
    if (missingIds.length) {
      for (const id of missingIds) selectedIds.delete(id);
      updateSelectionBar();
    }
    schedulePlacesRefresh();
    const message = missingIds.length
      ? `已更新 ${updatedIds.length} 张照片，${missingIds.length} 张不存在`
      : `已更新 ${updatedIds.length} 张照片`;
    showToast(message, missingIds.length ? "error" : "success");
  } catch (err) {
    rollbackPhotos(previousPhotos);
    showToast(err.message, "error");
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

function initUploadProgress(files) {
  const entries = files.map((file) => ({
    file,
    name: file.name,
    size: file.size,
    loadedBytes: 0,
    state: "queued",
    message: "等待上传",
    finished: false,
    element: null,
    statusElement: null,
  }));
  uploadProgressState = {
    entries,
    byFile: new Map(files.map((file, index) => [file, entries[index]])),
    totalFiles: files.length,
    totalBytes: files.reduce((sum, file) => sum + file.size, 0),
    stage: "准备上传",
  };
  $("upload-progress").classList.remove("hidden");
  const list = $("upload-file-list");
  list.innerHTML = "";
  for (const entry of entries) {
    const item = document.createElement("li");
    item.className = "upload-file-item";
    item.dataset.state = entry.state;
    const name = document.createElement("span");
    name.className = "upload-file-name";
    name.textContent = entry.name;
    name.title = entry.name;
    const status = document.createElement("span");
    status.className = "upload-file-status";
    status.textContent = entry.message;
    item.append(name, status);
    entry.element = item;
    entry.statusElement = status;
    list.appendChild(item);
  }
  renderUploadProgress();
}

function resetUploadProgress() {
  if (uploadProgressFrame !== null) {
    cancelAnimationFrame(uploadProgressFrame);
    uploadProgressFrame = null;
  }
  uploadProgressState = null;
  const progress = $("upload-progress");
  if (progress) progress.classList.add("hidden");
  const list = $("upload-file-list");
  if (list) list.innerHTML = "";
}

function scheduleUploadProgressRender() {
  if (uploadProgressFrame !== null) return;
  uploadProgressFrame = requestAnimationFrame(() => {
    uploadProgressFrame = null;
    renderUploadProgress();
  });
}

function renderUploadProgress() {
  const state = uploadProgressState;
  if (!state) return;
  const uploadedBytes = state.entries.reduce((sum, entry) => sum + entry.loadedBytes, 0);
  const finishedFiles = state.entries.filter((entry) => entry.finished).length;
  const percent =
    state.totalBytes > 0
      ? Math.min(100, Math.max(0, Math.round((uploadedBytes / state.totalBytes) * 100)))
      : 0;
  const bytesText = `${formatFileSize(uploadedBytes)} / ${formatFileSize(state.totalBytes)}`;
  $("upload-progress-stage").textContent = state.stage;
  $("upload-progress-count").textContent = `已完成 ${finishedFiles} / ${state.totalFiles} 张`;
  $("upload-progress-bytes").textContent = bytesText;
  $("upload-progress-percent").textContent = `${percent}%`;
  const track = $("upload-progress-track");
  track.setAttribute("aria-valuenow", String(percent));
  track.setAttribute("aria-valuetext", `${percent}% · ${bytesText}`);
  $("upload-progress-bar").style.width = `${percent}%`;
  for (const entry of state.entries) {
    if (!entry.element) continue;
    entry.element.dataset.state = entry.state;
    if (entry.statusElement) entry.statusElement.textContent = entry.message;
  }
}

function setUploadProgressStage(stage) {
  if (!uploadProgressState) return;
  uploadProgressState.stage = stage;
  scheduleUploadProgressRender();
}

function failPendingUploadEntries(message) {
  if (!uploadProgressState) return;
  for (const entry of uploadProgressState.entries) {
    if (entry.finished) continue;
    entry.state = "failed";
    entry.message = message;
    entry.finished = true;
  }
  scheduleUploadProgressRender();
}

function putUploadFile(item, file, entry) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", item.upload_url);
    for (const [name, value] of Object.entries(item.headers || {})) {
      xhr.setRequestHeader(name, value);
    }
    xhr.upload.onprogress = (event) => {
      if (!entry) return;
      const loaded = event.lengthComputable ? Math.min(file.size, event.loaded) : file.size;
      entry.loadedBytes = Math.max(entry.loadedBytes, loaded);
      const filePercent =
        file.size > 0 ? Math.min(100, Math.round((entry.loadedBytes / file.size) * 100)) : 100;
      entry.state = "uploading";
      entry.message = `上传中 ${filePercent}%`;
      scheduleUploadProgressRender();
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        if (entry) {
          entry.loadedBytes = file.size;
          entry.state = "uploaded";
          entry.message = "已上传，等待保存";
        }
        scheduleUploadProgressRender();
        resolve(item);
      } else {
        reject(new Error(`上传失败 (${xhr.status})`));
      }
    };
    xhr.onerror = () => reject(new Error("网络错误"));
    xhr.onabort = () => reject(new Error("上传已取消"));
    xhr.send(file);
  });
}

async function uploadBatch(files, batchIndex, batchCount, tags, caption) {
  const errors = [];
  setUploadStatus(`正在准备第 ${batchIndex} / ${batchCount} 批…`);
  setUploadProgressStage(`正在准备第 ${batchIndex} / ${batchCount} 批`);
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
    const file = files[item.index];
    const entry = file && uploadProgressState ? uploadProgressState.byFile.get(file) : null;
    if (entry) {
      entry.state = "failed";
      entry.message = item.message;
      entry.finished = true;
    }
  }

  setUploadStatus(`正在上传第 ${batchIndex} / ${batchCount} 批…`);
  setUploadProgressStage(`正在上传第 ${batchIndex} / ${batchCount} 批`);
  const uploadResults = await Promise.all(
    presign.items.map(async (item) => {
      const file = files[item.index];
      const entry = file && uploadProgressState ? uploadProgressState.byFile.get(file) : null;
      if (!file) return { error: "上传文件缺失", entry };
      if (entry) {
        entry.state = "uploading";
        entry.message = "上传中 0%";
      }
      scheduleUploadProgressRender();
      try {
        const uploaded = await putUploadFile(item, file, entry);
        return { item: uploaded, entry };
      } catch (err) {
        return { error: `${file.name}: ${err.message}`, entry };
      }
    }),
  );
  const uploadedItems = [];
  for (const result of uploadResults) {
    if (result.error) {
      errors.push(result.error);
      if (result.entry) {
        result.entry.state = "failed";
        result.entry.message = result.error;
        result.entry.finished = true;
      }
    } else {
      uploadedItems.push(result.item);
    }
  }
  scheduleUploadProgressRender();
  if (!uploadedItems.length) return { uploadedCount: 0, errors };

  const itemEntries = new Map();
  for (const item of uploadedItems) {
    const file = files[item.index];
    const entry = file && uploadProgressState ? uploadProgressState.byFile.get(file) : null;
    if (!entry) continue;
    entry.state = "saving";
    entry.message = "保存中…";
    itemEntries.set(String(item.photo_id), entry);
  }
  scheduleUploadProgressRender();
  setUploadStatus(`正在保存第 ${batchIndex} / ${batchCount} 批…`);
  setUploadProgressStage(`正在保存第 ${batchIndex} / ${batchCount} 批`);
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
  const confirmedIds = new Set();
  for (const photo of confirmed.photos) {
    const photoId = String(photo.id);
    confirmedIds.add(photoId);
    const entry = itemEntries.get(photoId);
    if (entry) {
      entry.state = "done";
      entry.message = "已完成";
      entry.finished = true;
    }
  }
  for (const item of confirmed.errors) {
    errors.push(`${item.filename}: ${item.message}`);
    const entry = itemEntries.get(String(item.photo_id));
    if (entry) {
      entry.state = "failed";
      entry.message = item.message;
      entry.finished = true;
    }
  }
  for (const [photoId, entry] of itemEntries) {
    if (confirmedIds.has(photoId) || entry.finished) continue;
    entry.state = "failed";
    entry.message = "未确认";
    entry.finished = true;
  }
  scheduleUploadProgressRender();
  return { uploadedCount: confirmed.photos.length, errors };
}

function updateUploadSelection() {
  if (!uploadBusy) resetUploadProgress();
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
  uploadMoodPicker?.setDisabled(busy);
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
  resetUploadProgress();
  $("file").value = "";
  uploadMoodPicker?.clear();
  $("caption").value = "";
  setUploadBusy(false);
  setUploadError("");
  setUploadStatus("");
  $("file-selection").textContent = "可一次选择多张照片，自动分批上传。";
}

async function refreshAfterUpload() {
  const tasks = [loadPlaces()];
  if (placesView === "cards") tasks.push(loadPhotos(0));
  await Promise.all(tasks);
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
  const mood = uploadMoodPicker ? uploadMoodPicker.getValue() : null;
  const tags = mood ? mood.replace(/[,，]/g, " ") : "";
  const caption = $("caption").value;
  let uploadedCount = 0;
  initUploadProgress(valid);
  setUploadBusy(true);
  setUploadStatus(`准备上传 ${valid.length} 张照片…`);
  try {
    for (let i = 0; i < batches.length; i += 1) {
      const result = await uploadBatch(batches[i], i + 1, batches.length, tags, caption);
      uploadedCount += result.uploadedCount;
      errors.push(...result.errors);
    }
    setUploadProgressStage(errors.length ? "上传结束，部分文件失败" : "上传完成");
    if (uploadedCount > 0) {
      hideUploadForm();
      if (errors.length) setAppError(errors.join("；"));
      const message = errors.length
        ? `已上传 ${uploadedCount} 张，${errors.length} 个文件未成功`
        : `已上传 ${uploadedCount} 张照片`;
      showToast(message, errors.length ? "error" : "success");
      await refreshAfterUpload();
    } else {
      setUploadError(errors.join("；") || "上传失败");
    }
  } catch (err) {
    failPendingUploadEntries(err.message);
    setUploadProgressStage("上传中断");
    if (uploadedCount > 0) {
      hideUploadForm();
      setAppError(err.message);
      showToast(`已上传 ${uploadedCount} 张，其余上传中断`, "error");
      await refreshAfterUpload();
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
$("places-view-cards").addEventListener("click", () => setPlacesView("cards"));
$("places-view-overview").addEventListener("click", () => setPlacesView("overview"));
$("overview-slide-prev").addEventListener("click", () => stepOverviewSlide(-1));
$("overview-slide-next").addEventListener("click", () => stepOverviewSlide(1));
$("overview-view-photos").addEventListener("click", viewOverviewPlacePhotos);
$("overview-slide-frame").addEventListener("mouseenter", () => {
  overviewSlideshowHovered = true;
  stopOverviewSlideshow();
});
$("overview-slide-frame").addEventListener("mouseleave", () => {
  overviewSlideshowHovered = false;
  startOverviewSlideshow();
});
$("overview-slide-frame").addEventListener("focusin", () => {
  overviewSlideshowFocused = true;
  stopOverviewSlideshow();
});
$("overview-slide-frame").addEventListener("focusout", (event) => {
  if (event.relatedTarget && $("overview-slide-frame").contains(event.relatedTarget)) return;
  overviewSlideshowFocused = false;
  startOverviewSlideshow();
});
$("upload-btn").addEventListener("click", openUploadPanel);
$("file").addEventListener("change", updateUploadSelection);
$("cancel-upload").addEventListener("click", closeUploadPanel);
$("submit-upload").addEventListener("click", upload);
$("prev-page").addEventListener("click", () => loadPhotos(currentPage - 1));
$("next-page").addEventListener("click", () => loadPhotos(currentPage + 1));
$("page-size").addEventListener("change", () => {
  const nextSize = Number($("page-size").value);
  if (!PAGE_SIZE_OPTIONS.includes(nextSize) || nextSize === pageSize) return;
  pageSize = nextSize;
  loadPhotos(0);
});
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
$("lightbox-edit-info").addEventListener("click", () => {
  if (lightboxPhoto) openLocationEditor([lightboxPhoto]);
});
for (const modeName of ["batch-caption-mode", "batch-mood-mode", "batch-location-mode"]) {
  document.querySelectorAll(`input[name="${modeName}"]`).forEach((input) => {
    input.addEventListener("change", updateLocationEditorBatchState);
  });
}
$("lightbox-favorite").addEventListener("click", () => {
  if (lightboxPhoto) setPhotoFavorite(lightboxPhoto.id, !lightboxPhoto.favorite);
});
$("favorite-selected").addEventListener("click", () => {
  const selectedPhotos = currentPhotos.filter((photo) => selectedIds.has(photo.id));
  const allFavorite =
    selectedPhotos.length > 0 && selectedPhotos.every((photo) => Boolean(photo.favorite));
  setSelectedFavorite(!allFavorite);
});
$("hidden-photos-toggle").addEventListener("click", () => {
  setHiddenViewActive(!hiddenViewActive);
});
$("hide-selected").addEventListener("click", () => {
  const selectedPhotos = currentPhotos.filter((photo) => selectedIds.has(photo.id));
  const allHidden =
    selectedPhotos.length > 0 && selectedPhotos.every((photo) => Boolean(photo.hidden));
  setSelectedHidden(!allHidden);
});
$("lightbox-hide").addEventListener("click", () => {
  if (lightboxPhoto) setPhotoHidden(lightboxPhoto.id, !lightboxPhoto.hidden);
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
$("location-search-input").addEventListener("input", scheduleLocationSearch);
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
  setSplashMode("login");
  const splashDelay = waitSplashAdvance(LOGIN_SPLASH_MIN_MS);
  const authenticated = await api("/api/session")
    .then(() => true)
    .catch(() => false);
  if (authenticated) {
    showApp({ hideSplash: false });
    await splashDelay;
    hideSplash();
    return;
  }
  await splashDelay;
  showLogin();
  hideSplash();
}

$("splash-screen").addEventListener("click", () => {
  if (splashMode === "login") skipSplash();
});
$("welcome-splash-enter").addEventListener("click", () => {
  if (!$("welcome-splash-enter").disabled) finishWelcomeSplash();
});
$("back-to-top").addEventListener("click", scrollPageToTop);
window.addEventListener("scroll", scheduleBackToTopUpdate, { passive: true });
document.addEventListener(
  "keydown",
  (event) => {
    if (splashMode !== "login") return;
    if (event.key !== "Escape" && event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    skipSplash();
  },
  { capture: true },
);

function initMoodPickers() {
  uploadMoodPicker = createMoodPicker("upload-mood-picker");
  editMoodPicker = createMoodPicker("edit-mood-picker");
}

initMoodPickers();
initDesktopPet();
updateBackToTopVisibility();
checkSession();
