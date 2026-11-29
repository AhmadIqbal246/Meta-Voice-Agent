import { api } from "@/services/api";

export type DocumentStatus = "processing" | "ready" | "failed";

export type KnowledgeDocument = {
  id: number;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: DocumentStatus;
  chunk_count: number;
  error_message: string;
  created_at: string;
  updated_at: string;
};

export type ChatRole = "user" | "assistant";

export type ChatHistoryItem = {
  role: ChatRole;
  text: string;
};

export type ChatResponse = {
  answer: string;
  sources: string[];
  has_documents: boolean;
  error: boolean;
};

export const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"] as const;
export const MAX_UPLOAD_MB = 10;
export const MAX_QUESTION_CHARS = 2000;

/** Returns an error message, or null when the file can be uploaded. */
export function validateUploadFile(file: File): string | null {
  const name = file.name.toLowerCase();
  if (!ALLOWED_EXTENSIONS.some((extension) => name.endsWith(extension))) {
    return `Unsupported file type. Allowed: ${ALLOWED_EXTENSIONS.join(", ")}.`;
  }
  if (file.size === 0) {
    return "The file is empty.";
  }
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
    return `File is too large. Maximum size is ${MAX_UPLOAD_MB} MB.`;
  }
  return null;
}

export async function listDocuments() {
  const { data } = await api.get<KnowledgeDocument[]>("/knowledge/documents");
  return data;
}

export async function uploadDocument(file: File, onProgress?: (percent: number) => void) {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post<KnowledgeDocument>("/knowledge/documents", form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    },
  });
  return data;
}

export async function deleteDocument(documentId: number) {
  await api.delete(`/knowledge/documents/${documentId}`);
}

export async function sendTestChat(question: string, history: ChatHistoryItem[]) {
  const { data } = await api.post<ChatResponse>("/knowledge/chat", { question, history });
  return data;
}
