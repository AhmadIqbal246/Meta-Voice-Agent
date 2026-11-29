import { api } from "@/services/api";

export type FacebookAccount = {
  connected: boolean;
  facebook_user_id?: string;
  name?: string;
  email?: string;
  connected_at?: string;
  token_expires_at?: string | null;
};

export type FacebookPage = {
  id: number;
  page_id: string;
  name: string;
  category: string;
  tasks: string[];
  synced_at: string;
};

export type BusinessPortfolio = {
  id: number;
  business_id: string;
  name: string;
  synced_at: string;
};

export type WhatsAppPhoneNumber = {
  id: number;
  business_id: string;
  business_name: string;
  waba_id: string;
  waba_name: string;
  phone_number_id: string;
  display_phone_number: string;
  verified_name: string;
  quality_rating: string;
  code_verification_status: string;
  synced_at: string;
};

export async function getFacebookLoginUrl() {
  const { data } = await api.get<{ url: string }>("/social/facebook/login");
  return data.url;
}

export async function getFacebookConnectUrl() {
  const { data } = await api.get<{ url: string }>("/social/facebook/connect");
  return data.url;
}

export async function getFacebookAccount() {
  const { data } = await api.get<FacebookAccount>("/social/facebook/account");
  return data;
}

export async function disconnectFacebookAccount() {
  const { data } = await api.post<{ connected: boolean; detail: string }>(
    "/social/facebook/disconnect",
  );
  return data;
}

export async function getFacebookPages() {
  const { data } = await api.get<FacebookPage[]>("/social/facebook/pages");
  return data;
}

export async function syncFacebookPages() {
  const { data } = await api.post<FacebookPage[]>("/social/facebook/pages/sync");
  return data;
}

export async function getBusinesses() {
  const { data } = await api.get<BusinessPortfolio[]>("/social/facebook/businesses");
  return data;
}

export async function getWhatsAppNumbers() {
  const { data } = await api.get<WhatsAppPhoneNumber[]>("/social/facebook/whatsapp");
  return data;
}

export async function syncWhatsApp() {
  const { data } = await api.post<{
    businesses: BusinessPortfolio[];
    phone_numbers: WhatsAppPhoneNumber[];
  }>("/social/facebook/whatsapp/sync");
  return data;
}
