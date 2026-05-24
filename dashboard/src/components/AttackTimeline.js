import React from "react";
import {
  Line
} from "react-chartjs-2";
import {
  Chart,
  LineElement,
  CategoryScale,
  LinearScale,
  PointElement
} from "chart.js";

Chart.register(LineElement, CategoryScale, LinearScale, PointElement);

function AttackTimeline({ timeline }) {

  const data = {
    labels: timeline.map(t => t.time),
    datasets: [
      {
        label: "Anomaly Score",
        data: timeline.map(t => t.value),
        borderColor: "red",
        fill: false
      }
    ]
  };

  return (
    <div className="card">
      <h3>📈 Live Attack Timeline</h3>
      <Line data={data} />
    </div>
  );
}

export default AttackTimeline;