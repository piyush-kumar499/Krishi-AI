const URGENCY_STYLES = {
  URGENT: "bg-red-100 border-red-400 text-red-800",
  WARN: "bg-amber-100 border-amber-400 text-amber-800",
  WATCH: "bg-yellow-100 border-yellow-400 text-yellow-800",
  MONITOR: "bg-blue-100 border-blue-400 text-blue-800",
  NO_ACTION: "bg-green-100 border-green-400 text-green-800",
};

const URGENCY_EMOJI = {
  URGENT: "\uD83D\uDD34",
  WARN: "\uD83D\uDFE0",
  WATCH: "\uD83D\uDFE1",
  MONITOR: "\uD83D\uDD35",
  NO_ACTION: "\uD83D\uDFE2",
};

const URGENCY_LABEL = {
  URGENT: "Act today",
  WARN: "Within 2 days",
  WATCH: "Within 5 days",
  MONITOR: "Within 7 days",
  NO_ACTION: "No action needed",
};

export default function RiskCard({ risk }) {
  const colorClass = URGENCY_STYLES[risk.urgency] || URGENCY_STYLES.WATCH;
  const emoji = URGENCY_EMOJI[risk.urgency] || "\uD83D\uDFE1";
  const deadlineLabel = URGENCY_LABEL[risk.urgency] || risk.deadline;

  const probPct = Math.round(risk.probability * 100);

  return (
    <div className={`rounded-xl border-2 p-5 ${colorClass} transition-all hover:shadow-lg`}>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="font-semibold text-lg">{risk.name_hi}</h3>
          <p className="text-sm opacity-75">{risk.name}</p>
        </div>
        <span className="text-3xl">{emoji}</span>
      </div>

      <div className="mb-3">
        <div className="flex justify-between text-sm mb-1">
          <span className="font-medium">Probability</span>
          <span className="font-bold text-xl">{probPct}%</span>
        </div>
        <div className="w-full bg-white/50 rounded-full h-2.5">
          <div className="h-2.5 rounded-full transition-all duration-500 bg-current"
            style={{ width: `${Math.min(probPct, 100)}%` }} />
        </div>
        <p className="text-xs mt-1 opacity-60">{risk.confidence_band || `${probPct}% \u00b1 5%`}</p>
      </div>

      <div className="space-y-2 text-sm">
        <div className="border-t border-white/30 pt-2">
          <p className="font-medium">Treatment (उपचार):</p>
          <p>{risk.treatment_hi}</p>
          <p className="text-xs opacity-70">{risk.treatment_en}</p>
        </div>

        <div className="flex gap-3 flex-wrap">
          <span className="bg-white/40 rounded px-2 py-1">
            Cost: <strong>Rs.{risk.cost_per_acre}</strong>/acre
          </span>
          <span className="bg-white/40 rounded px-2 py-1">
            Saves: <strong>Rs.{risk.savings_per_acre}</strong>/acre
          </span>
          <span className="bg-white/60 rounded px-2 py-1 font-bold">
            ROI: {risk.roi}x
          </span>
        </div>

        <div className="flex items-center justify-between mt-2 pt-2 border-t border-white/30">
          <span className="font-medium">{deadlineLabel}</span>
          <span className="text-xs opacity-60">Score: {risk.priority_score}</span>
        </div>
      </div>
    </div>
  );
}
