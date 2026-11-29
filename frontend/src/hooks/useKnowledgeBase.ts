"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { getErrorMessage } from "@/services/api";
import {
  deleteDocument,
  listDocuments,
  uploadDocument,
  validateUploadFile,
  type KnowledgeDocument,
} from "@/services/knowledge";

const POLL_INTERVAL_MS = 3000;

export function useKnowledgeBase() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const mounted = useRef(true);

  const refresh = useCallback(async (options: { silent?: boolean } = {}) => {
    if (!options.silent) {
      setLoading(true);
    }
    try {
      const data = await listDocuments();
      if (mounted.current) {
        setDocuments(data);
        if (!options.silent) {
          setError("");
        }
      }
    } catch (err) {
      if (mounted.current) {
        setError(getErrorMessage(err, "Unable to load documents."));
      }
    } finally {
      if (mounted.current && !options.silent) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    listDocuments()
      .then((data) => {
        if (mounted.current) {
          setDocuments(data);
        }
      })
      .catch((err) => {
        if (mounted.current) {
          setError(getErrorMessage(err, "Unable to load documents."));
        }
      })
      .finally(() => {
        if (mounted.current) {
          setLoading(false);
        }
      });
    return () => {
      mounted.current = false;
    };
  }, []);

  const hasProcessing = documents.some((document) => document.status === "processing");

  useEffect(() => {
    if (!hasProcessing) {
      return;
    }
    const timer = window.setTimeout(() => {
      void refresh({ silent: true });
    }, POLL_INTERVAL_MS);
    return () => window.clearTimeout(timer);
  }, [hasProcessing, documents, refresh]);

  const upload = useCallback(async (file: File) => {
    setError("");
    setNotice("");
    const validationError = validateUploadFile(file);
    if (validationError) {
      setError(validationError);
      return false;
    }
    setUploading(true);
    setUploadProgress(0);
    try {
      const created = await uploadDocument(file, setUploadProgress);
      setDocuments((current) => [created, ...current.filter((item) => item.id !== created.id)]);
      setNotice(`"${created.filename}" uploaded. Processing has started.`);
      return true;
    } catch (err) {
      setError(getErrorMessage(err, "Upload failed."));
      return false;
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, []);

  const remove = useCallback(async (documentId: number) => {
    setError("");
    setNotice("");
    setDeletingId(documentId);
    try {
      await deleteDocument(documentId);
      setDocuments((current) => current.filter((item) => item.id !== documentId));
      setNotice("Document removed from the knowledge base.");
    } catch (err) {
      setError(getErrorMessage(err, "Could not delete the document."));
    } finally {
      setDeletingId(null);
    }
  }, []);

  return {
    documents,
    loading,
    uploading,
    uploadProgress,
    deletingId,
    error,
    notice,
    refresh,
    upload,
    remove,
  };
}
