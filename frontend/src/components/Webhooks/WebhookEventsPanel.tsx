"use client";

import { useCallback, useEffect, useState } from "react";

import { Button } from "@/components/ReusableUi/Button";
import { getErrorMessage } from "@/services/api";
import { listWebhookEvents, type WebhookEvent } from "@/services/webhooks";

export function WebhookEventsPanel() {
  const [events, setEvents] = useState<WebhookEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await listWebhookEvents();
      setEvents(data);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load webhook events."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

  return (
    <section className="panel p-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold">Webhook Events</h1>
          <p className="muted mt-1 max-w-2xl text-sm">
            Incoming Meta Page and WhatsApp messaging events received by{" "}
            <code>/api/social/webhooks/meta</code>.
          </p>
        </div>
        <Button variant="secondary" onClick={() => void loadEvents()} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh"}
        </Button>
      </div>
      {error ? <p className="alert alert-error mt-4">{error}</p> : null}
      <div className="mt-5">
        {loading && events.length === 0 ? (
          <p className="muted text-sm">Loading events...</p>
        ) : events.length === 0 ? (
          <p className="rounded-[var(--radius-sm)] border border-border bg-bg-muted p-4 text-sm muted">
            No webhook events yet. Configure Meta webhooks with your ngrok HTTPS callback, then send
            a test message.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Object</th>
                  <th>Kind</th>
                  <th>Sender</th>
                  <th>Text</th>
                </tr>
              </thead>
              <tbody>
                {events.map((event) => (
                  <tr key={event.id}>
                    <td>{new Date(event.received_at).toLocaleString()}</td>
                    <td>{event.object_type || "—"}</td>
                    <td>{event.event_kind || event.field || "—"}</td>
                    <td>{event.sender_id || "—"}</td>
                    <td>{event.message_text || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
