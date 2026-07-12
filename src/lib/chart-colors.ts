// Admin dashboard uses a fixed light chart surface, so we pin the
// light-mode steps from the validated reference palette (see dataviz skill).
export const CHART = {
  surface: "#fcfcfb",
  gridline: "#e1e0d9",
  axis: "#c3c2b7",
  textPrimary: "#0b0b0b",
  textSecondary: "#52514e",
  textMuted: "#898781",
  seriesPrimary: "#2a78d6", // categorical slot 1 / sequential hue, blue
  seriesPrimaryLight: "#9ec5f4", // sequential step 200
};

export const STATUS_COLORS: Record<string, string> = {
  PENDING: "#fab219", // warning
  PAID: "#0ca30c", // good
  FULFILLED: "#0ca30c", // good
  CANCELED: "#d03b3b", // critical
  REFUNDED: "#ec835a", // serious
};
