import { create } from 'zustand';

interface ExamLockState {
  isLiveExam: boolean;
  setLiveExam: (active: boolean) => void;
}

export const useExamLockStore = create<ExamLockState>((set) => ({
  isLiveExam: false,
  setLiveExam: (isLiveExam) => set({ isLiveExam }),
}));
