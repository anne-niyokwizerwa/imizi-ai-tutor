import type { ChapterStudyPack } from "../types/learning";

const DB_NAME = "imizi_offline_db";
const DB_VERSION = 1;
const STORE_NAME = "offline_chapters";

// Prototype cap: fewer than 10 chapters cached offline for mobile efficiency.
export const MAX_OFFLINE_CHAPTERS = 5;

function openOfflineDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "chapter.id" });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

export async function listOfflineChapters(): Promise<ChapterStudyPack[]> {
  if (typeof indexedDB === "undefined") return [];
  const db = await openOfflineDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const store = tx.objectStore(STORE_NAME);
    const req = store.getAll();
    req.onsuccess = () => resolve((req.result as ChapterStudyPack[]) || []);
    req.onerror = () => reject(req.error);
  });
}

export async function getOfflineChapter(chapterId: number): Promise<ChapterStudyPack | null> {
  if (typeof indexedDB === "undefined") return null;
  const db = await openOfflineDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const store = tx.objectStore(STORE_NAME);
    const req = store.get(chapterId);
    req.onsuccess = () => resolve((req.result as ChapterStudyPack) || null);
    req.onerror = () => reject(req.error);
  });
}

export async function saveOfflineChapter(pack: ChapterStudyPack): Promise<void> {
  const existing = await listOfflineChapters();
  const alreadySaved = existing.some((item) => item.chapter.id === pack.chapter.id);
  if (!alreadySaved && existing.length >= MAX_OFFLINE_CHAPTERS) {
    throw new Error(
      `Offline storage prototype limit reached (${MAX_OFFLINE_CHAPTERS} chapters max). Remove one before downloading another.`
    );
  }
  const db = await openOfflineDB();
  const record: ChapterStudyPack = {
    ...pack,
    saved_offline_at: new Date().toISOString(),
  };
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).put(record);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export async function removeOfflineChapter(chapterId: number): Promise<void> {
  if (typeof indexedDB === "undefined") return;
  const db = await openOfflineDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).delete(chapterId);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}
