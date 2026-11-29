"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useAuth } from "@/context/AuthContext";
import { AudioUnsupportedError, MicPermissionError, MicRecorder } from "@/lib/audio/mic-recorder";
import { PcmPlayer } from "@/lib/audio/pcm-player";
import { SpeechTranscriber } from "@/lib/audio/speech-transcriber";
import {
  END_REASON_LABELS,
  getVoiceSocketUrl,
  INPUT_SAMPLE_RATE,
  OUTPUT_SAMPLE_RATE,
  parseVoiceEvent,
  type VoiceEndReason,
  type VoiceServerEvent,
} from "@/services/voice";

export type CallState = "idle" | "connecting" | "live" | "ending" | "ended" | "error";

export type TranscriptEntry = {
  id: number;
  role: "user" | "agent";
  text: string;
  final: boolean;
};

const DRAIN_TIMEOUT_MS = 10000;
const HANGUP_TIMEOUT_MS = 4000;

export function useVoiceSession() {
  const { token } = useAuth();
  const [state, setState] = useState<CallState>("idle");
  const [error, setError] = useState("");
  const [endMessage, setEndMessage] = useState("");
  const [transferNumber, setTransferNumber] = useState("");
  const [hasDocuments, setHasDocuments] = useState<boolean | null>(null);
  const [agentSpeaking, setAgentSpeaking] = useState(false);
  const [searching, setSearching] = useState(false);
  const [muted, setMuted] = useState(false);
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);

  const socketRef = useRef<WebSocket | null>(null);
  const micRef = useRef<MicRecorder | null>(null);
  const playerRef = useRef<PcmPlayer | null>(null);
  const stateRef = useRef<CallState>("idle");
  const endedRef = useRef(false);
  const hangupTimerRef = useRef<number | null>(null);
  const transcriptIdRef = useRef(1);
  const transcriberRef = useRef<SpeechTranscriber | null>(null);
  /** True while the browser produces the caller transcript (Gemini's is then ignored). */
  const browserTranscriptRef = useRef(false);
  /** Bubble currently being filled by the browser transcriber. */
  const pendingUserEntryRef = useRef<number | null>(null);

  const updateState = useCallback((next: CallState) => {
    stateRef.current = next;
    setState(next);
  }, []);

  /** Release every audio/network resource. Safe to call more than once. */
  const cleanup = useCallback(async () => {
    if (hangupTimerRef.current) {
      window.clearTimeout(hangupTimerRef.current);
      hangupTimerRef.current = null;
    }
    transcriberRef.current?.stop();
    transcriberRef.current = null;
    browserTranscriptRef.current = false;
    pendingUserEntryRef.current = null;
    const socket = socketRef.current;
    socketRef.current = null;
    if (socket) {
      socket.onopen = null;
      socket.onmessage = null;
      socket.onerror = null;
      socket.onclose = null;
      if (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING) {
        socket.close(1000);
      }
    }
    const mic = micRef.current;
    micRef.current = null;
    await mic?.stop();
    const player = playerRef.current;
    playerRef.current = null;
    await player?.close();
    setAgentSpeaking(false);
    setSearching(false);
  }, []);

  const fail = useCallback(
    async (message: string) => {
      endedRef.current = true;
      setError(message);
      updateState("error");
      await cleanup();
    },
    [cleanup, updateState],
  );

  /** Server said the call is over: stop listening, let the last words play, then close. */
  const finish = useCallback(
    async (reason: VoiceEndReason) => {
      if (endedRef.current) {
        return;
      }
      endedRef.current = true;
      updateState("ending");
      transcriberRef.current?.stop();
      transcriberRef.current = null;
      await micRef.current?.stop();
      micRef.current = null;
      await playerRef.current?.waitUntilDrained(DRAIN_TIMEOUT_MS);
      setEndMessage(END_REASON_LABELS[reason] ?? END_REASON_LABELS.session_closed);
      updateState("ended");
      await cleanup();
    },
    [cleanup, updateState],
  );

  const appendTranscript = useCallback((role: "user" | "agent", text: string) => {
    setTranscript((current) => {
      const last = current[current.length - 1];
      if (last && last.role === role && !last.final) {
        return [...current.slice(0, -1), { ...last, text: last.text + text }];
      }
      // A new speaker closes the previous bubble.
      const closed = current.map((entry) => (entry.final ? entry : { ...entry, final: true }));
      return [...closed, { id: transcriptIdRef.current++, role, text: text.trimStart(), final: false }];
    });
  }, []);

  /** Create or update the caller's bubble from the browser transcriber. */
  const upsertUserUtterance = useCallback((text: string, final: boolean) => {
    // Decide the bubble id outside the state updater: updaters must stay pure
    // (React StrictMode runs them twice in development).
    let id = pendingUserEntryRef.current;
    if (id === null) {
      id = transcriptIdRef.current++;
      pendingUserEntryRef.current = id;
    }
    if (final) {
      pendingUserEntryRef.current = null;
    }
    const entryId = id;
    setTranscript((current) => {
      const index = current.findIndex((entry) => entry.id === entryId);
      if (index === -1) {
        // A new speaker closes the previous bubble.
        const closed = current.map((entry) => (entry.final ? entry : { ...entry, final: true }));
        return [...closed, { id: entryId, role: "user", text, final }];
      }
      return current.map((entry, i) => (i === index ? { ...entry, text, final } : entry));
    });
  }, []);

  const startBrowserTranscript = useCallback(
    (languageCode: string) => {
      if (!languageCode || !SpeechTranscriber.isSupported()) {
        return; // fall back to Gemini's transcript
      }
      const transcriber = new SpeechTranscriber({
        onText: upsertUserUtterance,
        onUnavailable: () => {
          // e.g. Chrome offline or speech service blocked: use Gemini's transcript instead.
          transcriberRef.current = null;
          browserTranscriptRef.current = false;
          pendingUserEntryRef.current = null;
        },
      });
      if (transcriber.start(languageCode)) {
        transcriberRef.current = transcriber;
        browserTranscriptRef.current = true;
      }
    },
    [upsertUserUtterance],
  );

  const handleEvent = useCallback(
    async (event: VoiceServerEvent) => {
      switch (event.type) {
        case "ready": {
          setHasDocuments(event.has_documents);
          const mic = micRef.current;
          if (!mic) {
            return;
          }
          try {
            await mic.start(INPUT_SAMPLE_RATE, (frame) => {
              const socket = socketRef.current;
              if (socket?.readyState === WebSocket.OPEN && stateRef.current === "live") {
                socket.send(frame);
              }
            });
            updateState("live");
            startBrowserTranscript(event.language_code);
          } catch {
            await fail("Could not start the microphone stream.");
          }
          return;
        }
        case "transcript":
          if (event.role === "user" && browserTranscriptRef.current) {
            return; // the browser transcribes the caller with a fixed language
          }
          appendTranscript(event.role, event.text);
          return;
        case "interrupted":
          playerRef.current?.flush();
          return;
        case "turn_complete":
          setTranscript((current) => current.map((entry) => ({ ...entry, final: true })));
          return;
        case "tool":
          if (event.name === "search_knowledge_base") {
            setSearching(event.status === "started");
          }
          return;
        case "transfer":
          setTransferNumber(event.number);
          return;
        case "ended":
          await finish(event.reason);
          return;
        case "error":
          if (stateRef.current === "connecting" || event.code === "unauthorized") {
            await fail(event.message);
          } else {
            setError(event.message);
          }
          return;
      }
    },
    [appendTranscript, fail, finish, startBrowserTranscript, updateState],
  );

  const start = useCallback(async () => {
    if (stateRef.current === "connecting" || stateRef.current === "live" || stateRef.current === "ending") {
      return;
    }
    if (!token) {
      setError("You are not logged in.");
      updateState("error");
      return;
    }
    setError("");
    setEndMessage("");
    setTransferNumber("");
    setTranscript([]);
    setMuted(false);
    endedRef.current = false;
    updateState("connecting");

    // Audio objects must be created inside the click handler (browser autoplay rules).
    const mic = new MicRecorder();
    let player: PcmPlayer;
    try {
      await mic.requestMicrophone();
      player = new PcmPlayer(OUTPUT_SAMPLE_RATE);
      await player.resume();
    } catch (err) {
      await mic.stop();
      const message =
        err instanceof MicPermissionError || err instanceof AudioUnsupportedError
          ? err.message
          : "Could not start audio.";
      setError(message);
      updateState("error");
      return;
    }
    micRef.current = mic;
    player.onActivityChange = setAgentSpeaking;
    playerRef.current = player;

    let socket: WebSocket;
    try {
      socket = new WebSocket(getVoiceSocketUrl());
    } catch {
      await fail("Could not connect to the voice server.");
      return;
    }
    socket.binaryType = "arraybuffer";
    socketRef.current = socket;

    socket.onopen = () => {
      socket.send(JSON.stringify({ type: "start", token }));
    };
    socket.onmessage = (message: MessageEvent<ArrayBuffer | string>) => {
      if (message.data instanceof ArrayBuffer) {
        playerRef.current?.play(message.data);
        return;
      }
      const event = parseVoiceEvent(message.data);
      if (event) {
        void handleEvent(event);
      }
    };
    socket.onerror = () => {
      // onclose follows with details; nothing to do here.
    };
    socket.onclose = () => {
      if (endedRef.current) {
        return;
      }
      void fail(
        stateRef.current === "connecting"
          ? "Could not reach the voice server. Is the backend running?"
          : "The connection to the voice server was lost.",
      );
    };
  }, [fail, handleEvent, token, updateState]);

  const hangUp = useCallback(() => {
    const socket = socketRef.current;
    if (stateRef.current !== "live" && stateRef.current !== "connecting") {
      return;
    }
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: "end" }));
      updateState("ending");
      // If the server doesn't confirm quickly, close locally.
      hangupTimerRef.current = window.setTimeout(() => {
        void finish("user_hangup");
      }, HANGUP_TIMEOUT_MS);
    } else {
      endedRef.current = true;
      setEndMessage(END_REASON_LABELS.user_hangup);
      updateState("ended");
      void cleanup();
    }
  }, [cleanup, finish, updateState]);

  const toggleMute = useCallback(() => {
    setMuted((current) => {
      const next = !current;
      micRef.current?.setMuted(next);
      // Don't transcribe speech the AI can't hear.
      if (next) {
        transcriberRef.current?.pause();
      } else {
        transcriberRef.current?.resume();
      }
      return next;
    });
  }, []);

  useEffect(() => {
    return () => {
      endedRef.current = true;
      void cleanup();
    };
  }, [cleanup]);

  return {
    state,
    error,
    endMessage,
    transferNumber,
    hasDocuments,
    agentSpeaking,
    searching,
    muted,
    transcript,
    start,
    hangUp,
    toggleMute,
  };
}
