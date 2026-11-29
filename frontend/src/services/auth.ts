import { api } from "@/services/api";

export type AuthUser = {
  id: number;
  name: string;
  email: string;
  facebook_connected: boolean;
};

export async function fetchMe() {
  const { data } = await api.get<AuthUser>("/auth/me");
  return data;
}
