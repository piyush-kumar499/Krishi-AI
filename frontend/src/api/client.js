const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function scanRisks({ district, crop, growth_stage, phone_number }) {
  const resp = await fetch(`${API_BASE}/api/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ district, crop, growth_stage, phone_number }),
  });
  if (!resp.ok) throw new Error(`Prediction failed: ${resp.statusText}`);
  return resp.json();
}

export async function getFarmerHistory(phone_number) {
  const resp = await fetch(`${API_BASE}/api/farmer/${phone_number}`);
  if (!resp.ok) throw new Error(`Fetch failed: ${resp.statusText}`);
  return resp.json();
}

export async function submitFeedback(prediction_id, outcome) {
  const resp = await fetch(`${API_BASE}/api/feedback?prediction_id=${encodeURIComponent(prediction_id)}&outcome=${encodeURIComponent(outcome)}`, {
    method: "POST",
  });
  if (!resp.ok) throw new Error(`Feedback failed: ${resp.statusText}`);
  return resp.json();
}
