export default function WeatherWidget({ forecast }) {
  if (!forecast || !forecast.length) return null;

  return (
    <div className="bg-white rounded-xl shadow-md p-6 border border-blue-200">
      <h3 className="font-semibold text-gray-800 mb-4">
        7-Day Forecast <span className="text-sm font-normal text-gray-500">मौसम पूर्वानुमान</span>
      </h3>
      <div className="grid grid-cols-7 gap-2">
        {forecast.map((day, i) => (
          <div key={i} className={`text-center p-3 rounded-lg text-sm ${
            i === 0 ? "bg-primary-50 border border-primary-200 font-medium" : "bg-gray-50"
          }`}>
            <p className="text-xs text-gray-500 font-medium">
              {i === 0 ? "Today" : new Date(day.date).toLocaleDateString("en", { weekday: "short" })}
            </p>
            <p className="text-xs text-gray-400">{day.date?.slice(5)}</p>
            <p className="text-lg font-bold text-gray-800 mt-1">{day.max_temp}{'\u00B0'}</p>
            <p className="text-sm text-gray-500">{day.min_temp}{'\u00B0'}</p>
            <div className="mt-2 space-y-0.5">
              <p className="text-blue-500 text-xs">{'\uD83D\uDCA7'} {day.rainfall}mm</p>
              <p className="text-gray-400 text-xs">{'\uD83D\uDCA8'} {day.wind}km/h</p>
              <p className="text-gray-400 text-xs">{'\uD83D\uDCA7'} {day.humidity}%</p>
              <p className="text-green-500 text-xs">ET0: {day.et0}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
