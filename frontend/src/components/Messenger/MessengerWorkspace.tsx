"use client";

import { Button } from "@/components/ReusableUi/Button";
import { ConversationList } from "@/components/Messenger/ConversationList";
import { MessageComposer } from "@/components/Messenger/MessageComposer";
import { MessageThread } from "@/components/Messenger/MessageThread";
import { useMessengerData } from "@/hooks/useMessengerData";

export function MessengerWorkspace() {
  const {
    pages,
    selectedPageId,
    setSelectedPageId,
    conversations,
    selectedConversationId,
    setSelectedConversationId,
    messages,
    loadingPages,
    loadingConversations,
    loadingMessages,
    sending,
    error,
    refreshAll,
    sendReply,
  } = useMessengerData();

  return (
    <section className="panel overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-border p-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold">Messenger</h1>
          <p className="muted mt-1 max-w-2xl text-sm">
            Select a connected Facebook Page, view inbound conversations, and send replies via the
            Messenger API.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="text-sm muted" htmlFor="messenger-page">
            Page
          </label>
          <select
            id="messenger-page"
            className="form-input min-w-[220px] cursor-pointer"
            value={selectedPageId}
            disabled={loadingPages || pages.length === 0}
            onChange={(event) => setSelectedPageId(event.target.value)}
          >
            {pages.length === 0 ? <option value="">No pages synced</option> : null}
            {pages.map((page) => (
              <option key={page.page_id} value={page.page_id}>
                {page.name || page.page_id}
              </option>
            ))}
          </select>
          <Button
            variant="secondary"
            onClick={() => {
              void refreshAll();
            }}
            disabled={loadingPages || loadingConversations || loadingMessages}
          >
            {loadingPages || loadingConversations || loadingMessages ? "Refreshing..." : "Refresh"}
          </Button>
        </div>
      </div>
      {error ? (
        <p className="alert alert-error m-5 whitespace-pre-wrap break-words">{error}</p>
      ) : null}
      {pages.length === 0 && !loadingPages ? (
        <div className="p-5 text-sm">
          <p className="font-medium">No Facebook Pages synced yet.</p>
          <p className="muted mt-1">
            Go to <strong>Connect Facebook</strong>, click <strong>Sync Pages</strong>, then return
            here and Refresh. Conversations appear after someone messages that Page.
          </p>
        </div>
      ) : (
        <div className="grid min-h-[480px] lg:grid-cols-[280px_1fr]">
          <div className="border-b border-border lg:border-b-0 lg:border-r">
            <ConversationList
              conversations={conversations}
              selectedId={selectedConversationId}
              loading={loadingConversations}
              onSelect={setSelectedConversationId}
            />
          </div>
          <div className="flex min-h-[420px] flex-col">
            {selectedConversationId == null ? (
              <p className="muted flex flex-1 items-center justify-center p-5 text-sm">
                Select a conversation to view messages.
              </p>
            ) : (
              <>
                <MessageThread messages={messages} loading={loadingMessages} />
                <MessageComposer
                  disabled={false}
                  sending={sending}
                  onSend={async (text) => {
                    await sendReply(text);
                  }}
                />
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
