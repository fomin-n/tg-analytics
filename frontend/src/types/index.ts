export interface ChannelMapPoint {
  id: string;
  handle: string;
  title: string;
  url: string;
  x: number;
  y: number;
  posts_count: number;
  last_post_at: string | null;
}

export interface ChannelMapMeta {
  embedding_model: string;
  projection: string;
  aggregation: string;
  channels_count: number;
  skipped_channels: string[];
  generated_at: string;
}

export interface ChannelMapResponse {
  points: ChannelMapPoint[];
  meta: ChannelMapMeta;
}
