import { useState } from "react";

const DISTRICTS = [
  { value: "Hardoi", label: "Hardoi (हरदोई)" },
  { value: "Sitapur", label: "Sitapur (सीतापुर)" },
  { value: "Barabanki", label: "Barabanki (बाराबंकी)" },
  { value: "Lucknow", label: "Lucknow (लखनऊ)" },
  { value: "Kanpur", label: "Kanpur (कानपुर)" },
  { value: "Varanasi", label: "Varanasi (वाराणसी)" },
  { value: "Agra", label: "Agra (आगरा)" },
  { value: "Gorakhpur", label: "Gorakhpur (गोरखपुर)" },
];

const CROPS = [
  { value: "wheat", label: "Wheat (गेहूं)" },
  { value: "rice", label: "Rice (चावल)" },
  { value: "maize", label: "Maize (मक्का)" },
  { value: "mustard", label: "Mustard (सरसों)" },
  { value: "sugarcane", label: "Sugarcane (गन्ना)" },
];

const STAGES = [
  { value: "sowing", label: "Sowing (बुवाई)" },
  { value: "tillering", label: "Tillering (कल्ले)" },
  { value: "jointing", label: "Jointing (गाँठ बनना)" },
  { value: "flowering", label: "Flowering (फूल आना)" },
  { value: "grain_filling", label: "Grain Filling (दाना भरना)" },
];

export default function InputPanel({ onSubmit, loading }) {
  const [form, setForm] = useState({
    district: "Hardoi",
    crop: "wheat",
    growth_stage: "tillering",
  });

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit(form);
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white rounded-xl shadow-md p-6 border border-primary-100">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">
        Enter Farm Details <span className="text-sm font-normal text-gray-500">फसल की जानकारी दर्ज करें</span>
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">District (जिला)</label>
          <select name="district" value={form.district} onChange={handleChange}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-primary-500">
            {DISTRICTS.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Crop (फसल)</label>
          <select name="crop" value={form.crop} onChange={handleChange}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-primary-500">
            {CROPS.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Growth Stage (चरण)</label>
          <select name="growth_stage" value={form.growth_stage} onChange={handleChange}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-primary-500">
            {STAGES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </select>
        </div>
        <div className="flex items-end">
          <button type="submit" disabled={loading}
            className="w-full bg-primary-600 hover:bg-primary-700 disabled:bg-primary-300 text-white font-semibold py-2.5 px-4 rounded-lg transition-colors shadow-md">
            {loading ? "Scanning..." : "Scan Risks \uD83D\uDD0D"}
          </button>
        </div>
      </div>
    </form>
  );
}
