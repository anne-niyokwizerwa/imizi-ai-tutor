import { apiFetch } from "./api";
import type {
  ChapterStudyPack,
  LearningDashboardData,
  TeacherStudentProgressRow,
} from "../types/learning";

export const learningApi = {
  getDashboard: () =>
    apiFetch<LearningDashboardData>("/learning/dashboard/", { method: "GET" }),

  getChapterStudyPack: (chapterId: number, touchTopicId?: number) => {
    const qs = touchTopicId ? `?touch_topic=${touchTopicId}` : "";
    return apiFetch<ChapterStudyPack>(`/learning/chapters/${chapterId}/study/${qs}`, {
      method: "GET",
    });
  },

  updateTopicProgress: (topicId: number, completed: boolean) =>
    apiFetch<{ topic_id: number; chapter_id: number; completed: boolean }>(
      `/learning/topics/${topicId}/progress/`,
      {
        method: "POST",
        body: JSON.stringify({ completed }),
      }
    ),

  getTeacherProgress: () =>
    apiFetch<{ total_topics: number; students: TeacherStudentProgressRow[] }>(
      "/learning/teacher-progress/",
      { method: "GET" }
    ),
};
