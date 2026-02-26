export type PageInfo = {
  page_index: number;
  image_path: string;
  width_px: number;
  height_px: number;
  dpi: number;
};

export type Detection = {
  class: string;
  bbox: [number, number, number, number];
  confidence: number;
  page_index: number;
  raw_features?: Record<string, unknown>;
};

export type TakeoffRow = {
  job_id: string;
  pdf_filename: string;
  page_index: number;
  item_type: string;
  length_mm: number;
  confidence: number;
  flags: string;
};
