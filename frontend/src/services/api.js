const API_BASE = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(
  /\/$/,
  ""
);

function buildFormData(params, distancesFile) {
  const formData = new FormData();
  formData.append("iterations", String(params.iterations));
  formData.append("image_width", String(params.imageWidth));
  formData.append("image_height", String(params.imageHeight));
  formData.append("margin", String(params.margin));

  if (params.seed !== "" && params.seed !== null && params.seed !== undefined) {
    formData.append("seed", String(params.seed));
  }
  if (distancesFile) {
    formData.append("distances_file", distancesFile);
  }
  return formData;
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function generatePoints(params, distancesFile = null) {
  const res = await fetch(`${API_BASE}/api/generate`, {
    method: "POST",
    body: buildFormData(params, distancesFile),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export async function downloadPointsCsv(params, distancesFile = null) {
  const res = await fetch(`${API_BASE}/api/generate/csv`, {
    method: "POST",
    body: buildFormData(params, distancesFile),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `CSV export failed (${res.status})`);
  }

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `synthetic_${params.iterations}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}