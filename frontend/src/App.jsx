import { useState } from "react";
import InputPanel from "./components/InputPanel";
import RiskCard from "./components/RiskCard";
import SummaryPanel from "./components/SummaryPanel";
import WeatherWidget from "./components/WeatherWidget";
import { scanRisks } from "./api/client";

function App() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleScan = async (params) => {
    setLoading(true);
    setError(null);
    try {
      const data = await scanRisks(params);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-green-50 to-emerald-100">
      <header className="bg-primary-700 text-white shadow-lg">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">KrishiRadar AI</h1>
            <p className="text-primary-200 text-sm">Predictive Crop Risk Intelligence</p>
          </div>
          <div className="text-right text-xs text-primary-200">
            <p>Powered by ML Models</p>
            <p>Not by LLM predictions</p>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        <InputPanel onSubmit={handleScan} loading={loading} />

        {error && (
          <div className="mt-6 bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
            Error: {error}
          </div>
        )}

        {result && (
          <div className="mt-8">
            {result.ndvi && (
              <div className="mb-4 bg-white rounded-lg shadow-sm border border-primary-100 p-4 flex items-center gap-4">
                <span className="text-sm font-medium text-gray-600">NDVI:</span>
                <span className="font-bold text-primary-600">{result.ndvi.ndvi_value}</span>
                <span className={`text-sm px-2 py-0.5 rounded-full ${
                  result.ndvi.health_status === "healthy" ? "bg-green-100 text-green-700" :
                  result.ndvi.health_status === "moderate" ? "bg-yellow-100 text-yellow-700" :
                  "bg-red-100 text-red-700"
                }`}>
                  {result.ndvi.health_status_hi} ({result.ndvi.health_status})
                </span>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 space-y-4">
                {result.weather_forecast && result.weather_forecast.length > 0 && (
                  <WeatherWidget forecast={result.weather_forecast} />
                )}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {result.risks && result.risks.map((risk, i) => (
                    <RiskCard key={i} risk={risk} />
                  ))}
                </div>
              </div>

              <div className="space-y-4">
                <SummaryPanel response={result} />
              </div>
            </div>

            <div className="mt-6">
              <div className="bg-primary-50 border border-primary-200 rounded-xl p-6">
                <h3 className="font-semibold text-primary-800 mb-3">
                  Hindi Action Plan <span className="text-sm font-normal">(कार्य योजना)</span>
                </h3>
                <pre className="text-sm text-primary-900 whitespace-pre-wrap font-sans leading-relaxed">
                  {result.hindi_action_plan}
                </pre>
              </div>
            </div>
          </div>
        )}
      </main>

      <footer className="bg-primary-800 text-primary-200 text-center py-4 mt-12">
        <p className="text-sm">KrishiRadar AI v1.0 — Powered by ML, not by LLM predictions</p>
      </footer>
    </div>
  );
}

export default App;
