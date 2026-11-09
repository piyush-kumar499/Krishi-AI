export default function SummaryPanel({ response }) {
  const score = response.overall_risk_score;
  const level = response.risk_level;
  const yieldData = response.yield_prediction || {};
  const market = response.market_advice || {};
  const pmfby = response.pmfby_triggered;
  const risks = response.risks || [];

  const totalCost = risks.reduce((s, r) => s + r.cost_per_acre, 0);
  const totalSaves = risks.reduce((s, r) => s + r.savings_per_acre, 0);
  const netBenefit = totalSaves - totalCost;
  const roiRatio = totalCost > 0 ? (totalSaves / totalCost).toFixed(1) : "0";

  const scoreColor = level === "HIGH" ? "#dc2626" : level === "MEDIUM" ? "#d97706" : "#16a34a";
  const circumference = 2 * Math.PI * 45;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="bg-white rounded-xl shadow-md p-6 border border-primary-100 space-y-6">
      <div>
        <h3 className="font-semibold text-gray-800 mb-4">Overall Risk Score (समग्र जोखिम)</h3>
        <div className="flex items-center gap-6">
          <div className="relative w-28 h-28">
            <svg className="w-28 h-28 transform -rotate-90" viewBox="0 0 100 100">
              <circle cx="50" cy="50" r="45" fill="none" stroke="#e5e7eb" strokeWidth="8" />
              <circle cx="50" cy="50" r="45" fill="none" stroke={scoreColor} strokeWidth="8"
                strokeDasharray={circumference} strokeDashoffset={offset}
                strokeLinecap="round" className="transition-all duration-1000" />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-bold" style={{ color: scoreColor }}>{score}</span>
              <span className="text-xs text-gray-500">/ 100</span>
            </div>
          </div>
          <div>
            <p className="text-lg font-bold" style={{ color: scoreColor }}>{level}</p>
            <p className="text-sm text-gray-500">{response.confidence_band}</p>
          </div>
        </div>
      </div>

      <div className="border-t pt-4">
        <h4 className="font-medium text-gray-700 mb-2">Yield Prediction (उपज अनुमान)</h4>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="bg-primary-50 rounded-lg p-3">
            <p className="text-gray-500">Normal Yield</p>
            <p className="font-bold text-lg">{yieldData.normal_yield || "-"} qt/acre</p>
          </div>
          <div className="bg-primary-50 rounded-lg p-3">
            <p className="text-gray-500">Predicted Range</p>
            <p className="font-bold text-lg">{yieldData.predicted_yield_low || "-"} - {yieldData.predicted_yield_high || "-"} qt/acre</p>
          </div>
        </div>
      </div>

      <div className="border-t pt-4">
        <h4 className="font-medium text-gray-700 mb-2">Investment vs Savings (निवेश बनाम बचत)</h4>
        <div className="grid grid-cols-3 gap-3 text-sm">
          <div className="bg-red-50 rounded-lg p-3 text-center">
            <p className="text-gray-500">Total Cost</p>
            <p className="font-bold text-red-600">Rs.{totalCost}</p>
          </div>
          <div className="bg-green-50 rounded-lg p-3 text-center">
            <p className="text-gray-500">Total Savings</p>
            <p className="font-bold text-green-600">Rs.{totalSaves}</p>
          </div>
          <div className="bg-primary-50 rounded-lg p-3 text-center">
            <p className="text-gray-500">Net Benefit / ROI</p>
            <p className="font-bold text-primary-600">+Rs.{netBenefit} ({roiRatio}x)</p>
          </div>
        </div>
      </div>

      <div className="border-t pt-4">
        <h4 className="font-medium text-gray-700 mb-2">Market Advice (मंडी सलाह)</h4>
        <div className="flex items-center gap-3">
          <span className="text-xl font-bold">Rs.{market.price_per_quintal || "-"}/qt</span>
          <span className={`text-sm px-2 py-1 rounded-full font-medium ${
            market.trend === "up" ? "bg-green-100 text-green-700" :
            market.trend === "down" ? "bg-red-100 text-red-700" :
            "bg-gray-100 text-gray-700"
          }`}>
            {market.trend === "up" ? "\u2191" : market.trend === "down" ? "\u2193" : "\u2192"} {Math.abs(market.trend_pct || 0)}%
          </span>
          <span className="text-sm font-medium">{market.advice} - {market.advice_hi}</span>
        </div>
      </div>

      {pmfby && (
        <div className="border-t pt-4">
          <div className="bg-amber-50 border border-amber-300 rounded-lg p-3 flex items-start gap-2">
            <span className="text-xl">\u26A0\uFE0F</span>
            <div>
              <p className="font-medium text-amber-800">PMFBY Insurance Triggered</p>
              <p className="text-sm text-amber-700">
                आपकी फसल में बीमा दावे की संभावना है। कृपया अपने बैंक या कृषि कार्यालय में संपर्क करें।
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
