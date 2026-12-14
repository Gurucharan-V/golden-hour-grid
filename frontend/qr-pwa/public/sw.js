// Service Worker for Golden Hour Grid QR PWA
// Precaches corridor data for offline use

const CACHE_NAME = 'golden-hour-grid-v1';
const STATIC_ASSETS = [
  '/',
  '/manifest.json',
  '/icon-192.png'
];

const API_CACHE_NAME = 'golden-hour-grid-api-v1';
const API_CACHE_URLS = [
  '/api/backend/hospitals?trauma_capable=true',
  '/api/backend/first-aid-nodes?is_active=true',
  '/api/backend/ambulance-bases?is_active=true',
  '/api/backend/grid/a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11/cells'
];

// Install - precache static assets
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(STATIC_ASSETS);
    })
  );
  self.skipWaiting();
});

// Activate - clean old caches
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames
          .filter((name) => name !== CACHE_NAME && name !== API_CACHE_NAME)
          .map((name) => caches.delete(name))
      );
    })
  );
  self.clients.claim();
});

// Fetch - network first for API, cache first for static
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  // API requests - network first, fallback to cache
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirstThenCache(event.request));
    return;
  }

  // Static assets - cache first
  event.respondWith(cacheFirstThenNetwork(event.request));
});

async function networkFirstThenCache(request) {
  try {
    const response = await fetch(request);
    if (response.ok) {
      const cache = await caches.open(API_CACHE_NAME);
      cache.put(request, response.clone());
    }
    return response;
  } catch (error) {
    const cached = await caches.match(request);
    if (cached) {
      return cached;
    }
    // Return offline fallback for critical endpoints
    if (request.url.includes('/dispatch')) {
      return new Response(JSON.stringify({
        error: 'offline',
        message: 'Using cached data. Some features may be unavailable.'
      }), {
        headers: { 'Content-Type': 'application/json' }
      });
    }
    throw error;
  }
}

async function cacheFirstThenNetwork(request) {
  const cached = await caches.match(request);
  if (cached) {
    // Optionally update cache in background
    fetch(request).then((response) => {
      if (response.ok) {
        caches.open(CACHE_NAME).then((cache) => cache.put(request, response));
      }
    }).catch(() => {});
    return cached;
  }

  try {
    const response = await fetch(request);
    if (response.ok) {
      const cache = await caches.open(CACHE_NAME);
      cache.put(request, response.clone());
    }
    return response;
  } catch (error) {
    // Return offline page for navigation requests
    if (request.mode === 'navigate') {
      return caches.match('/');
    }
    throw error;
  }
}

// Background sync for offline scan logs
self.addEventListener('sync', (event) => {
  if (event.tag === 'sync-scan-logs') {
    event.waitUntil(syncScanLogs());
  }
});

async function syncScanLogs() {
  const db = await openDB();
  const tx = db.transaction('scan-logs', 'readwrite');
  const store = tx.objectStore('scan-logs');
  const logs = await store.getAll();

  for (const log of logs) {
    try {
      const response = await fetch('/api/backend/scan-logs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(log)
      });
      if (response.ok) {
        await store.delete(log.id);
      }
    } catch (error) {
      console.log('Sync failed for log:', log.id);
    }
  }
}

// IndexedDB helper for offline queue
function openDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('golden-hour-grid-offline', 1);
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
    request.onupgradeneeded = (event) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains('scan-logs')) {
        db.createObjectStore('scan-logs', { keyPath: 'id', autoIncrement: true });
      }
    };
  });
}

// Push notification handling (for future use)
self.addEventListener('push', (event) => {
  if (event.data) {
    const data = event.data.json();
    self.registration.showNotification(data.title, {
      body: data.body,
      icon: '/icon-192.png',
      badge: '/icon-72.png',
      tag: 'emergency-alert',
      requireInteraction: true
    });
  }
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil(
    clients.openWindow('/')
  );
});