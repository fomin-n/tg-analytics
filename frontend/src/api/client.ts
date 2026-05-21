import axios from "axios";
import type { ChannelMapResponse } from "../types";

const api = axios.create({ baseURL: "/api" });

export async function fetchChannelMap(): Promise<ChannelMapResponse> {
  const { data } = await api.get<ChannelMapResponse>("/channel-map");
  return data;
}
