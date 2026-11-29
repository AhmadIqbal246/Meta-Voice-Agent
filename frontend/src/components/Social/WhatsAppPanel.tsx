import { Button } from "@/components/ReusableUi/Button";
import type { BusinessPortfolio, WhatsAppPhoneNumber } from "@/services/social";

type WhatsAppPanelProps = {
  businesses: BusinessPortfolio[];
  phones: WhatsAppPhoneNumber[];
  disabled: boolean;
  syncing: boolean;
  onSync: () => void;
};

export function WhatsAppPanel({
  businesses,
  phones,
  disabled,
  syncing,
  onSync,
}: WhatsAppPanelProps) {
  return (
    <section className="panel p-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="font-display text-xl font-bold">WhatsApp Business Discovery</h2>
          <p className="muted mt-1 max-w-xl text-sm">
            Pull Business Portfolios, WhatsApp Business Account IDs, and connected phone numbers for
            chatbot work later.
          </p>
        </div>
        <Button variant="secondary" onClick={onSync} disabled={disabled || syncing}>
          {syncing ? "Syncing..." : "Sync WhatsApp"}
        </Button>
      </div>
      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide muted">
            Business Portfolios
          </h3>
          {businesses.length === 0 ? (
            <p className="rounded-[var(--radius-sm)] border border-border bg-bg-muted p-4 text-sm muted">
              No business portfolios stored yet.
            </p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Business ID</th>
                  </tr>
                </thead>
                <tbody>
                  {businesses.map((business) => (
                    <tr key={business.id}>
                      <td>{business.name || "—"}</td>
                      <td>{business.business_id}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
        <div>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide muted">
            WhatsApp Phone Numbers
          </h3>
          {phones.length === 0 ? (
            <p className="rounded-[var(--radius-sm)] border border-border bg-bg-muted p-4 text-sm muted">
              No WhatsApp numbers stored yet. The Facebook user must admin a Business Portfolio that
              owns a WABA with at least one phone number.
            </p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Number</th>
                    <th>WABA</th>
                    <th>Quality</th>
                  </tr>
                </thead>
                <tbody>
                  {phones.map((phone) => (
                    <tr key={phone.id}>
                      <td>
                        <div>{phone.display_phone_number || "—"}</div>
                        <div className="muted text-xs">{phone.phone_number_id}</div>
                      </td>
                      <td>
                        <div>{phone.waba_name || "—"}</div>
                        <div className="muted text-xs">{phone.waba_id}</div>
                      </td>
                      <td>{phone.quality_rating || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
