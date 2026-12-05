import type { SavedAnswer, SectionCode } from '../types/api';

export interface PersistedExamState {
  attemptId: number;
  examTitle?: string;
  mode?: string;
  strictMode?: boolean;
  sectionCode: SectionCode;
  remainingSec: number;
  answersByQid: Record<number, SavedAnswer>;
  updatedAt: string;
}

const DB_NAME = 'n3_mazii_exam_db';
const DB_VERSION = 1;
const STORE_NAME = 'exam_sessions';

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('IndexedDB unavailable'));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'attemptId' });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function saveExamProgressLocal(state: PersistedExamState): Promise<void> {
  try {
    const db = await openDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      tx.objectStore(STORE_NAME).put({
        ...state,
        updatedAt: new Date().toISOString(),
      });
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
    db.close();
  } catch {
    // Fallback gracefully to localStorage if IndexedDB fails in restricted mode
    try {
      localStorage.setItem(`${DB_NAME}_${state.attemptId}`, JSON.stringify(state));
    } catch {
      // ignore quota errors
    }
  }
}

export async function loadExamProgressLocal(
  attemptId: number,
): Promise<PersistedExamState | null> {
  try {
    const db = await openDb();
    const record = await new Promise<PersistedExamState | null>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const req = tx.objectStore(STORE_NAME).get(attemptId);
      req.onsuccess = () => resolve((req.result as PersistedExamState | undefined) ?? null);
      req.onerror = () => reject(req.error);
    });
    db.close();
    if (record) return record;
  } catch {
    // fallback below
  }
  try {
    const raw = localStorage.getItem(`${DB_NAME}_${attemptId}`);
    return raw ? (JSON.parse(raw) as PersistedExamState) : null;
  } catch {
    return null;
  }
}

export async function getLatestSavedExamProgress(): Promise<PersistedExamState | null> {
  try {
    const db = await openDb();
    const items = await new Promise<PersistedExamState[]>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => resolve((req.result as PersistedExamState[]) ?? []);
      req.onerror = () => reject(req.error);
    });
    db.close();
    if (!items.length) return null;
    items.sort((a, b) => (b.updatedAt || '').localeCompare(a.updatedAt || ''));
    return items[0];
  } catch {
    return null;
  }
}

export async function clearExamProgressLocal(attemptId: number): Promise<void> {
  try {
    const db = await openDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      tx.objectStore(STORE_NAME).delete(attemptId);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
    db.close();
  } catch {
    // ignore
  }
  try {
    localStorage.removeItem(`${DB_NAME}_${attemptId}`);
  } catch {
    // ignore
  }
}
